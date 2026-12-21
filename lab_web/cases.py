"""Local, read-only views of genuine completed or unsuccessful public sample runs."""

import json
import re
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
from vm_tools.code_search import structural_features
from stealer_agent.ranker_policy import verify_selection
from stealer_agent.investigation import CODE, checked_argument, excerpt, ledger
from stealer_agent.result_evidence import checked_flow
from stealer_agent.staging_evidence import checked_path
from stealer_agent.writer_destinations import compare_calls
from stealer_agent.journal import verify_journal
from stealer_agent.operation_context import valid_operations
from stealer_agent.operation_assertions import render
from stealer_agent.redaction import redact_document
from stealer_agent.demo_samples import registry
from .verdict import trace as verdict_trace
from .channels import channels, remember_shapes

ROOT = Path(__file__).resolve().parents[1]
RUN = re.compile(r"\d{8}T\d{6}_[a-f0-9]{8}")
DISPLAY_CODE = CODE | {"disassemble_python"}


def displayed(line):
    if re.search(r"(?:https?|ftp)://|[\w.+-]+@[\w.-]+|\b(?:\d{1,3}\.){3}\d{1,3}\b", line, re.I):
        return "⟦dòng có địa chỉ đã ẩn⟧"
    safe, _ = redact_document(excerpt(line))
    return safe


def read(path):
    return json.loads(path.read_bytes())


def samples():
    return registry(ROOT)


def directory(run):
    if not isinstance(run, str) or not RUN.fullmatch(run):
        raise ValueError("Mã lượt chạy không hợp lệ.")
    folder = (ROOT / "runs" / run).resolve()
    if folder.parent != (ROOT / "runs").resolve() or not folder.is_dir():
        raise ValueError("Không tìm thấy lượt chạy.")
    return folder


def trusted_report(run):
    data = read(directory(run) / "report.redacted.json")
    entry = samples().get(data.get("sample"), {})
    if (
        not entry
        or data.get("run_id") != run
        or data.get("sample_sha256") != entry["sha256"]
        or data.get("evidence_kind") != entry["evidence_kind"]
    ):
        raise ValueError("Tên tệp, SHA-256 hoặc nguồn của lượt chạy chưa khớp danh mục trên máy này.")
    return data


def history():
    base = ROOT / "runs"
    result = []
    for path in sorted(base.glob("*/report.redacted.json"), reverse=True):
        try:
            r = trusted_report(path.parent.name)
        except (ValueError, OSError):
            continue
        result.append(
            {
                "run": r["run_id"],
                "sample": r["sample"],
                "model": r["model"]["tag"],
                "status": r["status"],
            }
        )
    return result


def absorb(records, obs):
    if obs.get("tool") not in DISPLAY_CODE or obs.get("status") != "ok":
        return
    eid = obs["evidence_id"]
    rec = records.setdefault(
        eid,
        {
            k: obs[k]
            for k in ("evidence_id", "tool", "sample_sha256", "output_sha256", "status")
        },
    )
    if (
        rec["output_sha256"] != obs["output_sha256"]
        or rec["sample_sha256"] != obs["sample_sha256"]
    ):
        raise ValueError("Nguồn trích dẫn thay đổi.")
    rec.setdefault("line_map", {}).update({r["line"]: r["text"] for r in obs["lines"]})
    if obs.get("backend"):
        rec["backend"] = obs["backend"]
    facts = rec.setdefault("operation_facts", [])
    for link in obs.get("context_links", []):
        if link not in rec.setdefault("context_links", []):
            rec["context_links"].append(link)
    if "archive_link" in obs:
        rec["archive_link"] = obs["archive_link"]
    if "staging_link" in obs:
        rec["staging_link"] = obs["staging_link"]
    if "row_use" in obs:
        rec["row_use"] = obs["row_use"]
    if "result_flow" in obs:
        rec["result_flow"] = obs["result_flow"]
    for f in obs.get("operation_facts", []):
        if f not in facts:
            facts.append(f)


def review_anchors(raw, projected):
    original = {r["line"]: r for r in raw["lines"]}
    shown = {r["line"]: r["text"] for r in projected["lines"]}
    for group in raw.get("search_groups", []):
        n = group["anchor_line"]
        query = group["query"]
        numbers = range(max(1, n - 3), min(raw["total_lines"], n + 6) + 1)
        if any(i not in original for i in numbers) or n not in shown:
            continue
        rows = [original[i] for i in numbers]
        ref = {
            "eid": raw["evidence_id"],
            "tool": raw["tool"],
            "output_sha256": raw["output_sha256"],
            "line": n,
            "end": n,
            "query": query,
            "text": excerpt(shown[n]),
            "anchor_sha256": sha256(original[n]["text"].encode()).hexdigest(),
            "features": structural_features(rows, n - numbers.start, query),
        }
        ident = sha256(
            json.dumps([ref[k] for k in ("output_sha256", "line", "query")]).encode()
        ).hexdigest()
        yield {"fact": "anchor_" + ident, **ref}


def query_label(query):
    if query is None:
        return None
    return query if isinstance(query, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_ .(]{0,79}", query) else "⟦đã ẩn⟧"


def ranker_note(arguments, raw):
    """Read the choice from the VM reply bound to this particular request."""
    requested = arguments.get("consensus_ranker", False)
    if not requested and "ranker_comparison" not in raw:
        return ""
    if requested is not True or raw.get("evidence_id") != arguments.get("evidence_id"):
        raise ValueError("Lượt so sánh khác nguồn yêu cầu.")
    if raw.get("status") != "ok":
        return ""
    if raw.get("search_query") != arguments.get("query"):
        raise ValueError("Truy vấn xếp hạng khác với lệnh đã gửi.")
    selection = verify_selection(raw)
    ranker = "10.000 tệp" if selection["selected"] == "candidate" else "gốc"
    return (f" · Chọn bản {ranker} · Dòng bản gốc {selection['deployed']}"
            f" · Dòng bản 10.000 tệp {selection['candidate']}")


def trace_search(attempts, event):
    """Join observed searches by step. Never infer a past status from the final map."""
    step = event.get("step")
    kind = event["event"]
    if kind == "hypothesis_open":
        if step in attempts:
            raise ValueError("Trùng bước mở giả thuyết.")
        attempts[step] = {
            "step": step,
            "edge": event["edge"],
            "query": query_label(event.get("query")),
            "anchors": [],
            "source_refs": [],
            "windows": {},
            "status": None,
            "hits": None,
            "tool_status": None,
        }
    elif step in attempts:
        row = attempts[step]
        if kind == "action_dispatched":
            if event["action"] != "search_evidence":
                raise ValueError("Giả thuyết không khớp công cụ được gọi.")
            row["searched_eid"] = event["arguments"]["evidence_id"]
            if row["query"] is None:
                row["query"] = query_label(event["arguments"].get("query"))
            if "previous_anchors" in event["arguments"]:
                row["previous_anchors"] = event["arguments"]["previous_anchors"]
        elif kind == "observation":
            obs = event["model_visible"]
            observed = {line["line"] for line in obs.get("lines", [])}
            row["anchors"] = sorted(
                {
                    g["anchor_line"]
                    for g in obs.get("search_groups", [])
                    if g["anchor_line"] in observed
                }
            )
            if row["anchors"] and obs.get("tool") in CODE and obs.get("status") == "ok":
                for group in obs.get("search_groups", []):
                    old = group.get("replaces_anchor")
                    if old is not None:
                        new = group["anchor_line"]
                        if old not in row.get("previous_anchors", []) or new not in row["anchors"] or new in row["previous_anchors"]:
                            raise ValueError("Vị trí đọc thêm khác với lựa chọn đã gửi tới VM.")
                        row["replacement"] = {"previous": old, "opened": new}
                eid = obs["evidence_id"]
                raw = event["raw"]
                if row.get("searched_eid") != eid or any(
                    raw[k] != obs[k] for k in ("sample_sha256", "evidence_id", "output_sha256", "tool")
                ):
                    raise ValueError("Nguồn trả về khác chứng cứ của lệnh tìm.")
                row["source_refs"] = [{"eid": eid, "line": n, "end": n, "output_sha256": obs["output_sha256"]}
                                      for n in row["anchors"]]
                # The neighborhood must be reconstructible at this step, even if
                # a later page of the same decompilation fills earlier gaps.
                observed_source = {**obs, "line_map": {r["line"]: r["text"] for r in obs["lines"]}}
                row["windows"] = cited_windows({eid: observed_source}, {"nodes": [], "edges": []},
                                              [{"refs": row["source_refs"]}])
        elif kind == "hypothesis_result":
            if row["edge"] != event["edge"] or row["status"] is not None:
                raise ValueError("Kết quả không khớp bước điều tra.")
            row.update(
                status=event["status"],
                hits=event["hit_count"],
                tool_status=event["tool_status"],
            )


@lru_cache(maxsize=4)
def source(run, fingerprint):
    folder = directory(run)
    log = folder / "events.jsonl"
    verify_journal(log)
    r = trusted_report(run)
    records, timeline, anchors = {}, [], {}
    bytecode_records = {}
    bytecode_events = []
    from . import claim_origin
    origin_events = []
    attempts = {}
    operation_reviews = {}
    role_decisions = []
    recoveries = []
    component_events = []
    program_events = []
    identified_source = None
    link_audits = []
    uri_reviews = []
    uri_exchanges = []
    collection_events = []
    synthesis_answer = None
    column_reviews = {}
    reviewable = set()
    last = {}
    dispatched = {}
    termination = {"last_model_phase": None, "error_class": None, "model_unloaded": False}
    with log.open(encoding="utf8") as stream:
        for line in stream:
            e = json.loads(line)
            trace_search(attempts, e)
            last = e
            kind = e["event"]
            if (kind in claim_origin.DECISIONS or (kind in {"model_request", "model_response"}
                                                   and e.get("phase") in claim_origin.PHASES)):
                origin_events.append(e)
            if (kind in {"model_request", "model_response"} and e.get("phase") == "credential_read_choice") or kind == "collection_review":
                collection_events.append(e)
            if kind == "model_response" and e.get("phase") == "card_verdict":
                synthesis_answer = e
            if bytecode_records and (kind in {"evidence_cards_selected", "bytecode_class_checked", "card_claim_proposed"}
                                     or e.get("phase") == "card_generate"):
                bytecode_events.append(e)
            if kind in {"model_request", "model_response"} and e.get("phase") == "relative_uri_review":
                uri_exchanges.append(e)
            if kind == "relative_uri_review":
                uri_exchanges.append(e)
                uri_reviews.append({k:e[k] for k in ("site","answer","claim")})
            if kind == "operation_review_decision":
                operation_reviews[e["fact_id"]] = e["claim_id"] if e["selected"] else None
            if kind == "verdict_role_checked":
                role_decisions.append({k: e[k] for k in ("claim","role","status","witnesses","basis") if k in e})
            if kind == "send_recovery":
                recoveries.append(e["receipt"])
            if kind == "component_assessment" or e.get("phase") in {"component_function", "component_api_review"}:
                component_events.append(e)
            if kind == "literal_program_checked" or e.get("phase") == "literal_program_verdict":
                program_events.append(e)
            if kind == "link_source_checked":
                link_audits.append({k: e[k] for k in ("claim", "model_status", "read")})
            if kind == "column_review":
                column_reviews[e["claim_id"]] = (e["fact_ids"], e["ruling"], e["assessment"].get("column_basis"))
            if kind == "card_claim_review" and not e["check"]["supported"]:
                reviewable.add(e["claim_id"])
            desc = None
            if kind == "run_started":
                termination["memory_floor_bytes"] = e.get("config", {}).get("minimum_free_ram_mb", 256) * 1024 * 1024
            elif kind == "model_response" and "phase" in e:
                termination["last_model_phase"] = e["phase"]
            elif kind == "run_error":
                error_class = e.get("error", "").partition(":")[0]
                termination["error_class"] = error_class if re.fullmatch(r"[A-Za-z]{1,60}", error_class) else "unknown"
            elif kind == "model_unloaded":
                termination["model_unloaded"] = True
            if kind == "observation":
                o = e["model_visible"]
                raw = e["raw"]
                if raw["tool"] == "identify" and raw["status"] == "ok" and raw["backend"] == "stdlib-header-inspection":
                    identified_source = None
                    try:
                        facts = json.loads("".join(row["text"] for row in raw["lines"]))
                    except ValueError:
                        facts = {}
                    if (facts.get("sha256") == raw["sample_sha256"] == r["sample_sha256"]
                            and facts.get("format") == "Python source"):
                        identified_source = {"origin":"identify tool output, not an SLM conclusion",
                            "evidence_id":raw["evidence_id"],"backend":raw["backend"],
                            **{k:facts[k] for k in ("sha256","size_bytes","format","is_dotnet","pyinstaller_cookie_present") if k in facts}}
                if o["sample_sha256"] != r["sample_sha256"]:
                    raise ValueError("Mẫu trong nhật ký không khớp báo cáo.")
                if o.get("tool") == "disassemble_python":
                    absorb(bytecode_records, o)
                else:
                    absorb(records, o)
                    if o.get("tool") in CODE:
                        remember_shapes(records, e["raw"])
                if o.get("tool") in CODE and o.get("status") == "ok":
                    for ref in review_anchors(e["raw"], o):
                        anchors[ref["fact"]] = ref
                request = dispatched.pop(e.get("step"), {})
                action = request.get("action", o["tool"])
                if "action" in e and e["action"] != action:
                    raise ValueError("Công cụ trong quan sát khác hành động đã gửi VM.")
                source = f" · nguồn {o['tool']}" if action != o["tool"] else ""
                desc = f"{action} · {o['status']}{source} · {o['backend']} · {len(o.get('lines', []))} dòng"
                if action == "search_evidence":
                    desc += ranker_note(request.get("arguments", {}), raw)
            elif kind == "action_dispatched":
                dispatched[e["step"]] = e
                desc = e["action"]
            elif kind == "flow_review_inventory":
                desc = f"Đối chiếu đường truyền · {len(e['routes'])} đề xuất"
            elif kind == "flow_review_decision":
                if re.fullmatch(r"C[1-9][0-9]*", e["claim_id"]):
                    outcome = "có hỗ trợ" if e["decision"]["supported"] else "chưa đủ hỗ trợ"
                    desc = f"Qwen duyệt {e['claim_id']} · {outcome}"
            elif kind == "verdict_role_checked":
                desc = f"Kiểm nguồn cho {e['claim']} · {e['role']} · {e['status']}"
            elif kind == "hypothesis_open":
                desc = "Tìm liên kết " + e["edge"]
            elif kind == "dotnet_catalog_available":
                desc = "ILSpy vượt giới hạn khi đọc toàn assembly. VM trả " + str(e["choices"]) + " tên lớp để chọn."
            elif kind == "navigation_page_read":
                desc = f"Đọc trang {e['page']} sau khi tìm chưa thấy · dòng {e['anchor']} · nguồn {e['evidence_id']}"
            elif kind == "bytecode_class_checked":
                w = e['witness']
                status = "khớp" if e["confirmed"] else "chưa khớp"
                desc = f"Kiểm lệnh tạo lớp ở dòng {w['call']} · phản hồi Qwen {status} với bytecode."
            elif kind == "dotnet_type_read":
                desc = "ILSpy đã đọc lớp Qwen chọn: " + e["type_name"] + " · nguồn " + e["evidence_id"]
            elif kind == "hypothesis_result":
                desc = (
                    e["edge"]
                    + " · "
                    + e["status"]
                    + " · "
                    + str(e["hit_count"])
                    + " kết quả tìm"
                )
            elif kind in (
                "preflight",
                "run_started",
                "run_finished",
                "action_rejected",
                "run_error",
            ):
                desc = kind
            if desc:
                timeline.append(
                    {
                        "step": e.get("step"),
                        "time": e["timestamp"],
                        "event": kind,
                        "detail": desc,
                    }
                )
    if last.get("event") != "run_finished" or last["result"] != read(
        folder / "report.private.json"
    ):
        raise ValueError("Nhật ký thiếu bản ghi kết thúc khớp báo cáo.")
    if (
        last["result"]["sample_sha256"] != r["sample_sha256"]
        or last["result"]["model"]["digest"] != r["model"]["digest"]
    ):
        raise ValueError("Thông tin model hoặc mẫu không khớp.")
    saved = last["result"].get("investigation")
    recovery = last["result"]["analysis"].get("send_recovery")
    if recoveries != ([recovery] if recovery is not None else []):
        raise ValueError("Lượt bổ sung điểm gửi khác nhật ký.")
    if "role_checks" in last["result"]["analysis"] and role_decisions != last["result"]["analysis"]["role_checks"]:
        raise ValueError("Số lần kiểm nguồn theo vai trò khác nhật ký.")
    if verdict_trace(last["result"].get("analysis") or {}) != verdict_trace(r.get("analysis") or {}):
        raise ValueError("Các nguồn dẫn cho verdict khác với nhật ký gốc.")
    frozen_graph = redact_document(saved)[0] if saved is not None else None
    kept = {c["id"]: c for c in last["result"]["analysis"]["claims"]}
    analysis = last["result"]["analysis"]
    recorded_uris = analysis.get("relative_uri_reviews", [])
    def uri_selections(decisions):
        return [(d["site"], d["claim"]) for d in decisions]

    finished_report = last["result"]["status"].startswith("completed")
    if ((finished_report or recorded_uris) and recorded_uris != uri_reviews
            or uri_selections(r["analysis"].get("relative_uri_reviews", [])) != uri_selections(recorded_uris)):
        raise ValueError("Danh sách chỉ dấu URI khác nhật ký gốc.")
    if uri_reviews:
        from stealer_agent.uri_evidence import sites
        from .uri_review import check_exchange
        observed = sites(records, r["sample_sha256"])
        for i in range(len(uri_reviews)):
            triplet = uri_exchanges[3*i:3*i+3]
            if [e["event"] for e in triplet] != ["model_request", "model_response", "relative_uri_review"]:
                raise ValueError("Thiếu yêu cầu hoặc phản hồi Qwen trước khi ghi nhận định.")
            check_exchange(*triplet, observed, records, "vm_lines_api")
    if "relative_uri_sites" in last["result"] or "relative_uri_sites" in r:
        from stealer_agent.uri_evidence import sites
        observed = sites(records, r["sample_sha256"])
        if observed != last["result"].get("relative_uri_sites") or observed != r.get("relative_uri_sites"):
            raise ValueError("Bảng URI khác kết quả kiểm từ chứng cứ gốc.")
    component = analysis.get("component_assessment")
    program = analysis.get("literal_program_assessment")
    if program != r["analysis"].get("literal_program_assessment"):
        raise ValueError("Bản công bố khác phép kiểm mã lệnh toàn tệp.")
    if program or (program_events and finished_report):
        from stealer_agent.source_verdict import verify
        if not identified_source or identified_source != last["result"].get("file_facts"):
            raise ValueError("Định danh của tệp nguồn khác kết quả identify trong VM.")
        verify(last["result"], records, program_events, identified_source)
    if scope := analysis.get("literal_module_scope"):
        from stealer_agent.module_scope import literal_scope
        if scope != literal_scope(records, r["sample_sha256"]) or scope != r["analysis"].get("literal_module_scope"):
            raise ValueError("Kết luận về phạm vi mô-đun khác quan sát AST trong nhật ký.")
    elif r["analysis"].get("literal_module_scope"):
        raise ValueError("Báo cáo có phạm vi mô-đun thiếu sự kiện nguồn.")
    if component != r["analysis"].get("component_assessment"):
        raise ValueError("Phép kiểm thành phần khác báo cáo gốc.")
    if component is not None or component_events:
        from stealer_agent.component_identity import verify_record
        verify_record(last["result"], records, component_events)
    if (analysis.get("report_method") == "evidence-cards/18" or "collection_review" in analysis
            or (collection_events and finished_report)):
        from stealer_agent.collection_basis import verify_run
        if not synthesis_answer or json.loads(synthesis_answer["metrics"]["raw_response"]) != synthesis_answer["action"]:
            raise ValueError("Phản hồi tổng hợp khác JSON gốc của model.")
        verify_run(analysis, records, r["sample_sha256"], operation_reviews, collection_events, synthesis_answer["action"])
        if analysis.get("collection_review") != r["analysis"].get("collection_review"):
            raise ValueError("Phép duyệt câu thu thập khác báo cáo trên máy.")
    if analysis.get("report_method") in {"evidence-cards/17", "evidence-cards/18"}:
        from stealer_agent.link_source import source_read
        from stealer_agent.role_evidence import LINK
        checks = analysis["role_checks"]
        expected = []
        for index, dec in enumerate(checks):
            if dec["role"] != LINK or dec["status"] not in {"source_read_unverified","supported_by_review"}:
                continue
            read_site = source_read(dec, checks[:index], records, r["sample_sha256"])
            if bool(read_site) != (dec["status"] == "supported_by_review"):
                raise ValueError("Vai trò liên kết khác thao tác đọc từ VM.")
            expected.append({"claim":dec["claim"], "model_status":"supported_by_review","read":read_site})
            origin = next(w for w in dec["witnesses"] if w["part"] == "sensitive_source")
            records[origin["eid"]].setdefault("link_sources", []).append(expected[-1])
        if expected != link_audits:
            raise ValueError("Đối chiếu điểm đọc khác nhật ký.")
    terminal = {**kept, **{c["claim"]["id"]: c["claim"] for c in last["result"]["analysis"].get("rejected_claims", [])}}
    context_ids = set(last["result"]["analysis"].get("catch_context_claim_ids", []))
    send_ids = set(last["result"]["analysis"].get("verdict_support", {}).get("outbound_transfer_claim_ids", []))
    cited_sends = send_ids.intersection(last["result"]["analysis"].get("verdict_claim_ids", []))
    verified_sends = {}
    for record in records.values():
        record["reader_fields"] = reader_fields(record, operation_reviews, kept)
        record["other_send_sites"] = []
        record["send_claims"] = {}
        for f, refs, cid in bound_sites(record, operation_reviews, kept, {"smtp_send", "file_upload"}):
            if cid:
                record["send_claims"][f["fact_id"]] = {"id": cid, "cited_for_send": cid in cited_sends}
                site = {"claim": cid, "fact": f["fact_id"], "refs": refs}
                verified_sends[f["fact_id"]] = {**site, "operation": f["operation"]}
                if cid not in cited_sends:
                    record["other_send_sites"].append(site)
        record["catch_sites"] = [
            {"id": fact["fact_id"], "target": fact["inputs"]["call"], "refs": refs, "claim": claim,
             "context_only": claim in context_ids,
             "overlapping_claims": [cid for cid, c in kept.items() if cid != claim and all(
                 any(r["evidence_id"] == span["eid"] and r["line"] <= span["line"] and r["end_line"] >= span["end"]
                     for r in c["evidence"]) for span in refs)]}
            for fact, refs, claim in bound_sites(record, operation_reviews, kept, {"catch_message_argument"})
        ]
        for field in record["reader_fields"]:
            field["reviews"] = []
            for cid, (ids, ruling, basis) in column_reviews.items():
                if field["id"] not in ids or cid not in terminal:
                    continue
                refs = terminal[cid]["evidence"]
                if all(any(r["evidence_id"] == span["eid"] and r["line"] <= span["line"]
                           and span["end"] <= r["end_line"] for r in refs) for span in field["refs"]):
                    field["reviews"].append({"claim": cid, "ruling": ruling, "basis": basis, "kept": cid in kept})
    for site in (recovery or {}).get("sites", []):
        if verified_sends.get(site["fact"]) != {k:v for k,v in site.items() if k != "status"}:
            raise ValueError("Điểm gửi phục hồi khác kết quả VM và câu đã duyệt.")
    # Attach display-only sources after validating the original investigation.
    from .bytecode_origin import bind_origins
    bind_origins(bytecode_events, bytecode_records)
    for eid, record in bytecode_records.items():
        if eid in records:
            raise ValueError("Đầu ra bytecode trùng định danh với một nguồn khác.")
        records[eid] = {**record, "reader_fields":[], "other_send_sites":[], "catch_sites":[]}
    card_decision = None
    claim_origin.bind(origin_events, terminal, records)
    if synthesis_answer:
        raw_json = synthesis_answer.get("metrics", {}).get("raw_response")
        if raw_json and json.loads(raw_json) == synthesis_answer["action"]:
            card_decision = {"sequence":synthesis_answer["sequence"], "verdict":synthesis_answer["action"]["verdict"]}
    return (
        records,
        timeline,
        list(anchors.values()),
        frozen_graph,
        list(attempts.values()),
        reviewable,
        termination if last["result"]["status"] == "incomplete" else None,
        card_decision,
    )


def bound_sites(record, reviews, kept, kinds):
    """Link a parser site to a claim only if the complete statement and source match."""
    for fact in valid_operations(record):
        if fact["operation"] not in kinds:
            continue
        try:
            statement = render(fact)
        except ValueError:
            continue
        eid = record["evidence_id"]
        spans = fact["ranges"]
        refs = [{"eid": eid, "line": r["line"], "end": r["end_line"],
                 "output_sha256": record["output_sha256"]} for r in spans]
        claim = kept.get(reviews.get(fact["fact_id"]))
        expected = [{"evidence_id": eid, **r, "quote": "\n".join(
            record["line_map"][n] for n in range(r["line"], r["end_line"] + 1))} for r in spans]
        linked = claim and claim["text"] == statement and claim["evidence"] == expected
        yield fact, refs, claim["id"] if linked else None


def reader_fields(record, reviews, kept):
    from stealer_agent.reader_origin import origin_label
    result = []
    for fact, refs, claim in bound_sites(record, reviews, kept, {"reader_named_field", "reader_ordinal_field"}):
        column = fact["inputs"]["column"]
        # Limit this label to familiar schema identifiers. The source viewer masks literals.
        known = {"origin_url", "action_url", "username_value", "password_value",
                 "host_key", "name", "value", "encrypted_value", "username", "password"}
        ordinal = fact["operation"] == "reader_ordinal_field"
        show_column = column.isascii() and column.isdecimal() if ordinal else column in known
        result.append({"id": fact["fact_id"], "ordinal": ordinal,
                       "column": column if show_column else None,
                       **({"origin": origin} if (origin := origin_label(fact)) else {}),
                       "refs": refs, "claim": claim})
    return result


def cited_windows(records, graph, claims):
    """Display only recorded rows around a cited position, retaining visible gaps."""
    windows = {}
    parser_rows = {}
    from stealer_agent.module_scope import literal_scope
    for eid, record in records.items():
        scope = literal_scope({eid:record}, record.get("sample_sha256"))
        if scope:
            number = scope["line"]
            original = record["line_map"][number]
            expected = {"node":"LiteralAssignmentModule", "assignments":scope["assignments"],
                        "ast_sha256":scope["ast_sha256"],
                        "scope":"Every module statement assigns a string constant to one name. No calls or imports."}
            if original == json.dumps(expected, ensure_ascii=False):
                parser_rows[eid, number] = original
    for item in [*graph["nodes"], *graph["edges"], *claims]:
        references = [
            *item.get("refs", []),
            *item.get("leads", []),
            *item.get("trail", []),
            *item.get("path_check", {}).get("refs", []),
        ]
        if item.get("lead"):
            references.append(item["lead"])
        for ref in references:
            eid, start, end = ref["eid"], ref["line"], ref["end"]
            key = f"{eid}:{start}:{end}"
            record = records.get(eid)
            if key in windows or record is None or not 0 < start <= end:
                continue
            if (
                ref.get("output_sha256", record["output_sha256"])
                != record["output_sha256"]
            ):
                continue
            lines = record["line_map"]
            if start not in lines:
                continue
            # Two context rows on either side of a short citation. For long
            # citations label the omitted middle explicitly instead of joining it.
            before, after = max(1, start - 2), end + 2
            spans = (
                [(before, after)]
                if end - start < 48
                else [(before, start + 21), (end - 21, after)]
            )
            format_line = displayed if record["tool"] == "disassemble_python" else excerpt
            rows = [
                [n, parser_rows.get((eid, n)) or format_line(lines[n]), start <= n <= end]
                for lo, hi in spans
                for n in range(lo, hi + 1)
                if n in lines
            ]
            windows[key] = {
                "tool": record["tool"],
                "output_sha256": record["output_sha256"],
                "rows": rows,
            }
    return windows


def checked_writer_locations(records, graph, digest):
    """Open the siblings only after rebinding the terminal edge to the VM observations."""
    locations = []
    for edge in graph["edges"]:
        flow = edge.get("result_flow")
        if not flow:
            continue
        base = flow["refs"][0]
        rec = records[base["eid"]]
        verified = checked_flow(rec, checked_argument(rec, digest), checked_path(rec, digest))
        if (edge["id"] != "process-write" or edge["status"] != "supported"
                or verified != flow or edge["refs"] != flow["refs"]):
            raise ValueError("Đường nối trên bản đồ khác chứng cứ VM đã ghi.")
        for call in verified["calls"]:
            locations.append({"refs": [{**base, "line": n, "end": n}
                                       for n in (call["definition"], call["call"])]})
    return locations


def writer_destination_review(records, graph, digest, *, terminal):
    edge = next((item for item in graph["edges"] if item["id"] == "write-archive"), {})
    path = edge.get("path_check")
    if not path and "writer_destinations" not in edge:
        return None
    if not path or not path.get("refs"):
        raise ValueError("Thiếu nguồn kiểm đích ghi của lượt chạy.")
    base = path["refs"][0]
    record = records.get(base["eid"])
    if record is None or checked_path(record, digest) != path:
        raise ValueError("Đích ghi trên bản đồ khác nguồn VM đã lưu.")
    check = compare_calls(record, path)
    stored = "writer_destinations" in edge
    if stored and (not check or edge["writer_destinations"] != check):
        raise ValueError("Kết quả so đối số khác các dòng trong nhật ký.")
    if not check:
        return None
    numbers = [check["definition"], check["open"], check["first"],
               *(call["line"] for call in check["calls"]), check["archive_call"]]
    return {"origin": "terminal" if terminal and stored else "journal_replay",
            "check": check, "refs": [{**base, "line": n, "end": n} for n in numbers]}


def write_condition_review(records, graph, digest, *, terminal):
    from stealer_agent.archive_conditions import describe, write_conditions

    edge = next((item for item in graph["edges"] if item["id"] == "write-archive"), {})
    path = edge.get("path_check")
    stored = "write_conditions" in edge
    check = None
    if path:
        record = records.get(path["refs"][0]["eid"])
        if not record or checked_path(record, digest) != path:
            raise ValueError("Đường dẫn của nhánh ghi khác với nguồn VM.")
        flow = checked_flow(record, checked_argument(record, digest), path)
        check = write_conditions(record, path, flow)
    if stored and (not check or check != edge["write_conditions"]):
        raise ValueError("Điều kiện ghi khác với các dòng trong nhật ký.")
    if check:
        return {**check, "description": describe(check),
                "origin": "terminal" if terminal and stored else "journal_replay"}


def archive_cleanup_review(records, graph, digest, *, terminal):
    from stealer_agent.archive_order import archive_cleanup

    edge = next((e for e in graph["edges"] if e["id"] == "write-archive"), {})
    path = edge.get("path_check")
    check = None
    if path:
        record = records.get(path["refs"][0]["eid"])
        if record is None or checked_path(record, digest) != path:
            raise ValueError("Chứng cứ đường dẫn khác với nhật ký nguồn.")
        check = archive_cleanup(record, path)
    stored = "archive_cleanup" in edge
    if stored and (not check or check != edge["archive_cleanup"]):
        raise ValueError("Thứ tự lời gọi nén và xóa khác các dòng VM đã lưu.")
    if check:
        return {**check, "origin": "terminal" if terminal and stored else "journal_replay"}


def display_claim(c, records, *, rejected=False):
    refs = []
    for ref in c.get("evidence", []):
        eid, line = ref["evidence_id"], ref["line"]
        end = ref.get("end_line", line)
        quote = ref["quote"]
        if rejected:
            # An invalid quote can itself be the reason for rejection. Only
            # offer a source viewer when the displayed quote matches the log.
            rows = records.get(eid, {}).get("line_map", {})
            if not 0 <= end - line < 40 or any(
                n not in rows for n in range(line, end + 1)
            ):
                continue
            actual = "\n".join(rows[n] for n in range(line, end + 1))
            if not quote or (
                quote != actual if "end_line" in ref else quote not in actual
            ):
                continue
        refs.append(
            {
                "eid": eid,
                "line": line,
                "end": end,
                "text": (displayed if records.get(eid, {}).get("tool") == "disassemble_python"
                         else excerpt)(quote.split("\n")[0]),
            }
        )
    text = c.get("statement", c.get("text", ""))
    view = {"id": c["id"], "text": text, "refs": refs}
    for ref in refs:
        origin = records.get(ref["eid"], {}).get("claim_origins", {}).get(c["id"])
        if origin and origin["text"] == text:
            view["authorship"] = {k:v for k,v in origin.items() if k != "text"}
            break
    return view


def recent_reviews(folder, run, sample_digest, model_digest, *, parts=False):
    result = {}
    source_digest = None
    for path in sorted(
        folder.glob(("parts-reviews" if parts else "claim-reviews") + "/review_*/events.jsonl"),
        key=lambda p: p.stat().st_mtime_ns,
    ):
        # The UI can read the case while a review is appending. Only terminal
        # snapshots are displayed, and their full chain must verify.
        content = path.read_bytes()
        if not content.endswith(b"\n"):
            continue
        entries = content.splitlines()
        first, last = json.loads(entries[0]), json.loads(entries[-1])
        if (
            first["event"] == "review_started"
            and first.get("mode", "lines") == ("parts" if parts else "lines")
            and first["run"] == run
            and first["sample_sha256"] == sample_digest
            and first["model_digest"] == model_digest
            and last["event"] == "review_finished"
        ):
            verify_journal(path)
            if source_digest is None:
                source_digest = sha256(
                    (folder / "events.jsonl").read_bytes()
                ).hexdigest()
            if (
                first["source_journal_sha256"] != source_digest
                or last["display"]["claim"] != first["parent"]
                or last["display"]["id"] != path.parent.name
            ):
                raise ValueError("Lần đọc bổ sung không khớp nhật ký nguồn.")
            result[first["parent"]] = last["display"]
    return result


def case(run):
    r = trusted_report(run)
    log = directory(run) / "events.jsonl"
    records, timeline, anchors, frozen_graph, attempts, reviewable, termination, card_decision = source(
        run, (log.stat().st_size, log.stat().st_mtime_ns)
    )
    graph = (
        frozen_graph
        if frozen_graph is not None
        else ledger({k:v for k,v in records.items() if v["tool"] in CODE}, r["sample_sha256"])
    )
    analysis = r["analysis"]
    claims = [display_claim(c, records) for c in analysis["claims"]]
    rejected = []
    prior_reviews = recent_reviews(
        directory(run), run, r["sample_sha256"], r["model"]["digest"]
    )
    parts_reviews = recent_reviews(directory(run), run, r["sample_sha256"],
                                   r["model"]["digest"], parts=True)
    for entry in analysis.get("rejected_claims", []):
        c = display_claim(entry["claim"], records, rejected=True)
        rejected.append(
            {
                **c,
                "can_revisit": c["id"] in reviewable
                and entry["claim"]["kind"] == "behavior",
                "revisit": prior_reviews.get(c["id"]),
                "parts_review": parts_reviews.get(c["id"]),
                "reasons": entry.get("reasons", []),
                "review_note": entry.get("review_note"),
                "unverified_refs": len(entry["claim"].get("evidence", []))
                - len(c["refs"]),
            }
        )
    yara = []
    for p in sorted(directory(run).glob("yara/scan_*/result.json")):
        y = read(p)
        if y["analysis_run"] == run and y["sample_sha256"] == r["sample_sha256"]:
            yara.append(
                {
                    k: y[k]
                    for k in (
                        "matched",
                        "rule_names",
                        "yara_version",
                        "dataset_partition",
                        "files_scanned_in_partition",
                    )
                }
            )
    fields = [f for rec in records.values() for f in rec["reader_fields"]]
    other_sends = [s for rec in records.values() for s in rec["other_send_sites"]]
    catch_sites = [s for rec in records.values() for s in rec["catch_sites"]]
    role_points = checked_writer_locations(records, graph, r["sample_sha256"])
    channel_evidence = channels(records, r["sample_sha256"])
    role_points.extend(channel_evidence["calls"])
    destinations = writer_destination_review(records, graph, r["sample_sha256"], terminal=frozen_graph is not None)
    if destinations:
        role_points.append(destinations)
    conditions = write_condition_review(records, graph, r["sample_sha256"], terminal=frozen_graph is not None)
    if conditions:
        role_points.append(conditions)
    cleanup = archive_cleanup_review(records, graph, r["sample_sha256"], terminal=frozen_graph is not None)
    if cleanup:
        role_points.append(cleanup)
    scope_view = None
    if scope := analysis.get("literal_module_scope"):
        scope_ref = {"eid": scope["evidence_id"], "line": scope["line"], "end": scope["line"],
                     "tool": "python_ast", "output_sha256": scope["output_sha256"]}
        scope_view = {"assignments":scope["assignments"], "refs":[scope_ref]}
        program = analysis.get("literal_program_assessment")
        if program:
            scope_view.update(program=program, refs=program["refs"])
        role_points.append(scope_view)
    if analysis.get("component_assessment"):
        role_points.append({"refs": analysis["component_assessment"]["refs"]})
    link_sources = [s for rec in records.values() for s in rec.get("link_sources", [])]
    for s in link_sources:
        if s["read"]:
            role_points.append({"refs":[{**s["read"], "end":s["read"]["line"]}]})
    for decision in analysis.get("role_checks", []):
        for w in decision["witnesses"]:
            rec = records.get(w["eid"], {})
            if rec.get("output_sha256") != w["output_sha256"] or w["line"] not in rec.get("line_map", {}):
                raise ValueError("Dòng dùng để kiểm vai trò khác với nguồn VM.")
            role_points.append({"refs": [{**w, "end": w["line"]}]})
    from .dotnet_supplement import latest
    dotnet = any(rec["tool"] == "decompile_dotnet" for rec in records.values())
    supplement = latest(directory(run), run, r["sample_sha256"], r["model"]["digest"]) if dotnet else None
    from stealer_agent.contracts import REPORT_SCHEMA
    from stealer_agent.uri_evidence import pending_sites, sites as uri_sites
    from .uri_review import latest as latest_uri_review
    uri_rows = []
    for site in uri_sites(records,r["sample_sha256"]):
        refs = [{"eid":site["evidence_id"],"tool":"ILSpy","output_sha256":site["output_sha256"],
                 "line":n,"end":n} for n in (site["literal_line"],site["argument_line"])]
        uri_rows.append({"site":site,"refs":refs})
    uri_review = latest_uri_review(directory(run),run,records,r) if uri_rows else None
    if supplement:
        from .field_review import recent
        parent = directory(run) / "supplements" / supplement["id"]
        supplement["field_reviews"] = recent(parent, parent / "events.jsonl")
    questions = []
    for path in sorted(
        directory(run).glob("questions/q_*/events.jsonl"),
        key=lambda p: p.stat().st_mtime,
    ):
        verify_journal(path)
        with path.open(encoding="utf8") as stream:
            events = [json.loads(line) for line in stream]
        if (
            events
            and events[0].get("run") == run
            and events[-1].get("event") == "answered"
        ):
            questions.append(events[-1]["answer"])
    return {
        "run": run,
        "sample": r["sample"],
        "sha": r["sample_sha256"],
        "model": r["model"]["tag"],
        "status": r["status"],
        "verdict": analysis["verdict"],
        "component_assessment": analysis.get("component_assessment"),
        "code_sources":[{"eid":eid,"tool":r["tool"],"rows":len(r["line_map"]),
                         "first":min(r["line_map"]),"last":max(r["line_map"])} for eid,r in records.items()
                        if r["status"] == "ok" and r.get("line_map")],
        "literal_module": scope_view,
        "verdict_trace": verdict_trace(analysis),
        "card_verdict_response": card_decision,
        "termination": termination,
        "metrics": {
            k: r["metrics"].get(k)
            for k in (
                "elapsed_s",
                "model_calls",
                "tool_calls",
                "tool_errors",
                "prompt_tokens",
                "completion_tokens",
                "host_peak_rss_bytes",
                "model_vram_bytes_after_run",
                "minimum_observed_host_available_memory_bytes",
                "api_cost_usd",
            )
        },
        "timeline": timeline,
        "search_attempts": attempts,
        "graph": graph,
        "channel_evidence": channel_evidence,
        "writer_destination_review": destinations,
        "archive_cleanup_review": cleanup,
        "write_condition_review": conditions,
        "reader_fields": fields,
        "other_send_sites": other_sends,
        "uri_sites":uri_rows,
        "uri_can_review":(len(analysis["claims"]) + len(analysis.get("rejected_claims", []))
                          < REPORT_SCHEMA["properties"]["claims"]["maxItems"]
                          and any(pending_sites((row["site"] for row in uri_rows), analysis["claims"]))),
        "uri_origin":"terminal" if "relative_uri_sites" in r else "journal",
        "uri_review":uri_review,
        "uri_report_claims":[{"site":d["site"],"claim":d["claim"],
                              "retained":any(c["id"] == d["claim"] for c in analysis["claims"])}
                             for d in analysis.get("relative_uri_reviews", [])],
        "link_sources": link_sources,
        "catch_sites": catch_sites,
        "cited_windows": cited_windows(records, graph, claims + rejected + fields + catch_sites + role_points + other_sends
                                      + analysis.get("send_recovery", {}).get("sites", []) + uri_rows + [{"refs":anchors}]),
        "graph_origin": "terminal" if frozen_graph is not None else "reconstructed",
        "claims": claims,
        "rejected_claims": rejected,
        "transfer_proposed_claim_ids": analysis.get("transfer_evidence_claim_ids", []),
        "transfer_evidence_claim_ids": [c["id"] for c in claims
                                       if c["id"] in analysis.get("transfer_evidence_claim_ids", [])],
        "transfer_rejected_claim_ids": [c["id"] for c in rejected
                                       if c["id"] in analysis.get("transfer_evidence_claim_ids", [])],
        "can_supplement": dotnet,
        "supplement": supplement,
        "yara": yara,
        "anchors": anchors,
        "questions": questions,
    }


def records_for(run):
    log = directory(run) / "events.jsonl"
    return source(run, (log.stat().st_size, log.stat().st_mtime_ns))[0]
