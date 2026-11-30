"""Audit the model/VM identity boundary of a finished, registered web analysis."""
import argparse
from collections import Counter
from hashlib import sha256
import json

from lab_web.cases import ROOT, directory
from stealer_agent.demo_samples import CLEAN, SOURCE_CONTROL, registry
from stealer_agent.investigation import EDGES
from stealer_agent.journal import canonical
from stealer_agent.sample_binding import SampleBinding

EDGE_NAMES = {f"{src}-{dst}" for src, dst in EDGES}


def search_target(state, evidence_id):
    """Recover the controller's question from the actual request for this step."""
    investigation = state.get("investigation", {})
    if "missing_link_by_evidence" in investigation:
        edge = investigation["missing_link_by_evidence"].get(evidence_id)
        scope = "per_source"
    else:
        edge = investigation.get("missing_link")
        sources = [eid for eid, queries in state.get("search_query_hints", {}).items() if queries]
        scope = "single_source" if sources == [evidence_id] else "global"
    return {"prompt_edge": edge if isinstance(edge, str) and edge in EDGE_NAMES else None, "scope": scope}


def argument_origin(chosen, sent, model_id, sample, action):
    expected = dict(chosen)
    alias = expected.get("sample") == model_id and model_id != sample
    if alias:
        expected["sample"] = sample
    trimmed = (action == "search_evidence" and isinstance(expected.get("query"),str)
               and expected["query"] != expected["query"].strip())
    if trimmed:
        expected["query"] = expected["query"].strip()
    # Compare JSON encodings so a true flag cannot equal numeric 1.
    changed = sorted(k for k in expected if k not in sent or canonical(sent[k]) != canonical(expected[k]))
    return {"model_keys":sorted(expected),"sample_alias_resolved":alias,"query_trimmed":trimmed,
            "changed_or_missing":changed,"added_by_controller":sorted(sent.keys()-expected.keys())}


def audit(run, *, include_choices=False):
    path = directory(run) / "events.jsonl"
    previous = "0" * 64
    journal_hash = sha256()
    requests, responses, dispatches, observations = {}, set(), {}, set()
    phases = Counter()
    choices, query_options, selected_args, action_options = {}, {}, {}, {}
    controller_states, opened_edges, source_outputs = {}, {}, {}
    fields = ("messages", "schema", "evidence")
    exposure = dict.fromkeys(fields, 0)
    receipt = None
    started = final = source_digest = None
    with path.open("rb") as stream:
        for index, line in enumerate(stream, 1):
            journal_hash.update(line)
            event = json.loads(line)
            digest = event.pop("sha256")
            if (event["sequence"] != index or event["previous_sha256"] != previous
                    or sha256(canonical(event)).hexdigest() != digest):
                raise ValueError("Chuỗi băm nhật ký không khớp.")
            previous = digest
            kind = event["event"]
            if index == 1:
                if kind != "run_started":
                    raise ValueError("Thiếu thông tin đầu lượt.")
                started = event
                sample = event["sample"]
                registered = registry(ROOT)[sample]["sha256"]
                if event["config"].get("expected_sample_sha256") != registered:
                    raise ValueError("Lượt chưa ghim SHA-256 theo danh mục.")
                binding = SampleBinding(sample)
                neutral = event["config"].get("neutral_sample_id") is True
                model_id = binding.alias if neutral else sample
            if final is not None:
                raise ValueError("Nhật ký có dữ liệu sau bước kết thúc.")
            step = event.get("step")
            if kind == "sample_binding":
                if receipt or requests or not neutral or (
                    event["run"], event["sample"], event["alias"], event["expected_sha256"]
                ) != (run, sample, model_id, registered):
                    raise ValueError("Bản ghi ánh xạ mẫu không khớp.")
                receipt = event
            elif kind == "source_version":
                source_digest = sha256(canonical(event["files"])).hexdigest()
                if source_digest != event["manifest_sha256"]:
                    raise ValueError("Mã băm phiên bản nguồn không khớp.")
            elif kind == "model_request":
                key = (event["phase"], step)
                if key in requests or (neutral and not receipt):
                    raise ValueError("Thứ tự yêu cầu model không hợp lệ.")
                for field in fields:
                    exposure[field] += int(binding.contains_registry_data(event[field]))
                for field in ("messages", "schema"):
                    if sha256(canonical(event[field])).hexdigest() != event[field + "_sha256"]:
                        raise ValueError("Nội dung gửi model khác mã băm đã lưu.")
                if event["phase"] == "react":
                    states = [json.loads(msg["content"].removeprefix("CONTROLLER_STATE "))
                              for msg in event["messages"] if msg["content"].startswith("CONTROLLER_STATE ")]
                    if states and (len(states) != 1 or states[0].get("authorized_sample") != model_id):
                        raise ValueError("Mã mẫu trong trạng thái ReAct khác mã đã cấp.")
                    for branch in event["schema"].get("anyOf", []):
                        args = branch["properties"]["arguments"]
                        rule = args.get("properties", {}).get("sample")
                        if rule is not None and rule not in ({"const":model_id}, {"enum":[model_id]}):
                            raise ValueError("Schema cho phép chọn mã mẫu ngoài lượt.")
                    if include_choices:
                        controller_states[step] = states[0] if states else {}
                        branches = [b["properties"] for b in event["schema"].get("anyOf", [])]
                        action_options[step] = {b["action"].get("const") for b in branches}
                        options = action_options[step]
                        choices[step] = {"step":step, "request":index, "allowed_actions":len(options) if options and None not in options else None,
                                         "allowed_names":sorted(name for name in options if isinstance(name, str)),
                                         "response":None, "dispatch":None, "observation":None}
                        for b in branches:
                            if b["action"].get("const") == "search_evidence":
                                args = b["arguments"]["properties"]
                                if "const" in args["evidence_id"] and "enum" in args["query"]:
                                    query_options[step,args["evidence_id"]["const"]] = args["query"]["enum"]
                phases[event["phase"]] += 1
                requests[key] = None
            elif kind == "model_response":
                key = (event["phase"], step)
                if key not in requests or key in responses:
                    raise ValueError("Phản hồi model thiếu yêu cầu tương ứng.")
                responses.add(key)
                if key[0] == "react":
                    action = event["action"]
                    requests[key] = (action["action"], (action.get("arguments") or {}).get("sample"))
                    if include_choices:
                        selected_args[step] = action.get("arguments") or {}
                        choices[step].update(response=index, action=action["action"])
                        raw = event.get("metrics",{}).get("raw_response")
                        try:
                            choices[step]["ollama_json_matches"] = json.loads(raw) == action if raw is not None else None
                        except (ValueError,TypeError):
                            choices[step]["ollama_json_matches"] = False
            elif include_choices and kind == "hypothesis_open":
                if (("react", step) not in responses or step in dispatches or step in opened_edges
                        or event["edge"] not in EDGE_NAMES):
                    raise ValueError("Mục tiêu điều tra không khớp thứ tự của bước ReAct.")
                opened_edges[step] = event["edge"], index
            elif kind == "action_dispatched":
                if (step in dispatches or requests.get(("react", step)) != (event["action"], model_id)
                        or event["arguments"].get("sample") != sample):
                    raise ValueError("Lệnh tới VM khác lựa chọn của model hoặc sai mẫu.")
                dispatches[step] = event["action"]
                if include_choices:
                    row = choices[step]
                    if row["allowed_actions"] is not None and event["action"] not in action_options[step]:
                        raise ValueError("Công cụ đã gọi nằm ngoài schema của bước này.")
                    row["dispatch"] = index
                    row["arguments"] = argument_origin(selected_args[step],event["arguments"],model_id,sample,event["action"])
                    if event["action"] == "search_evidence":
                        args = event["arguments"]
                        selected_id = selected_args[step].get("evidence_id")
                        trace = search_target(controller_states[step], selected_id)
                        trace["opened_edge"], trace["opened_event"] = opened_edges.get(step, (None, None))
                        trace["same_source"] = None
                        trace["same_output"] = None
                        row["target"] = trace
                        choices_for_source = query_options.get((step,args["evidence_id"]))
                        row["query_options"] = len(set(choices_for_source)) if choices_for_source is not None else None
                        row["query_matched"] = (selected_args[step].get("query") == args["query"]
                                                and selected_args[step].get("evidence_id") == args["evidence_id"]
                                                and args["query"] in choices_for_source) if choices_for_source is not None else None
            elif kind == "observation":
                if step not in dispatches or step in observations:
                    raise ValueError("Quan sát VM thiếu lệnh tương ứng.")
                for response in (event["raw"], event["model_visible"]):
                    if (response["sample"], response["sample_sha256"]) != (sample, registered):
                        raise ValueError("Mẫu trong kết quả VM khác danh mục.")
                observations.add(step)
                if include_choices:
                    row = choices[step]
                    row["observation"] = index
                    raw, visible = event["raw"], event["model_visible"]
                    eid = raw.get("evidence_id")
                    raw_output = (raw.get("tool"), raw.get("output_sha256"))
                    visible_output = (visible.get("tool"), visible.get("output_sha256"))
                    if "target" in row:
                        selected_id = selected_args[step].get("evidence_id")
                        row["target"]["same_source"] = (
                            isinstance(selected_id, str) and "evidence_id" not in row["arguments"]["changed_or_missing"]
                            and all(event[key].get("evidence_id") == selected_id for key in ("raw", "model_visible")))
                        original = source_outputs.get(selected_id)
                        if original is not None:
                            row["target"]["same_output"] = (row["target"]["same_source"]
                                and raw.get("status") == visible.get("status") == "ok"
                                and original == raw_output == visible_output)
                    elif (dispatches[step] not in {"search_evidence", "read_evidence"}
                          and isinstance(eid, str) and eid == visible.get("evidence_id")
                          and raw.get("status") == visible.get("status") == "ok"
                          and all(raw_output) and raw_output == visible_output):
                        if source_outputs.setdefault(eid, raw_output) != raw_output:
                            raise ValueError("Một mã chứng cứ trỏ đến hai đầu ra gốc khác nhau.")
            elif include_choices and kind == "hypothesis_result":
                if step not in observations or opened_edges.get(step, (None,))[0] != event["edge"]:
                    raise ValueError("Kết quả kiểm giả thuyết thiếu quan sát của bước này.")
                choices[step].update(gap_result=event["status"], gap_event=index)
            elif kind == "run_finished":
                final = event["result"]
    if (not started or not final or not source_digest
            or (final["run_id"], final["sample"], final["sample_sha256"]) != (run, sample, registered)):
        raise ValueError("Thiếu kết quả có mã lượt và SHA-256 mẫu khớp.")
    if (len(responses) != final["metrics"]["model_calls"] or len(dispatches) != final["metrics"]["tool_calls"]
            or (neutral and (not receipt or any(exposure.values())))):
        raise ValueError("Số lượt gọi hoặc thông tin giấu tên khác nhật ký.")
    config = {k:v for k,v in started["config"].items() if k != "neutral_sample_id"}
    return {"run":run, "sample":sample, "sample_sha256":registered, "model_digest":final["model"]["digest"],
            "other_config_sha256":sha256(canonical(config)).hexdigest(), "source_sha256":source_digest,
            "report_method":final["analysis"].get("report_method"),
            "neutral_id":neutral, "model_id":model_id, "requests":len(requests), "responses":len(responses),
            "phases":dict(phases), "exposure":exposure, "dispatches":len(dispatches),
            "observations":len(observations), "status":final["status"], "verdict":final["analysis"]["verdict"],
            "seconds":final["metrics"]["elapsed_s"], "tool_errors":final["metrics"]["tool_errors"],
            "journal_sha256":journal_hash.hexdigest(),
            **({"react_choices":list(choices.values())} if include_choices else {})}


def compare(before, after):
    if (before["neutral_id"] or not after["neutral_id"] or before["run"] == after["run"]
            or any(before[k] != after[k] for k in ("sample", "sample_sha256", "model_digest", "other_config_sha256"))):
        raise ValueError("Hai lượt cần cùng mẫu, model và cấu hình phân tích ngoài cách đặt tên.")
    entry = registry(ROOT)[after["sample"]]
    label = "benign" if entry["evidence_kind"] in {CLEAN, SOURCE_CONTROL} else "malicious"
    return {"expected":label, "before":before, "after":after,
            "strict_correct":[row["status"].startswith("completed_") and row["verdict"] == label
                              for row in (before, after)],
            "method_changed":before["report_method"] != after["report_method"]}


def published():
    """Verify public counts against exported reports; the raw audit needs private journals."""
    folder = ROOT / "deliverables/real-demo-evidence"
    pairs = json.loads((folder / "model-identity-comparison.json").read_bytes())["pairs"]
    for pair in pairs:
        if compare(pair["before"], pair["after"]) != pair:
            raise ValueError("Bảng chấm verdict khác quy tắc đối chiếu.")
        for row in (pair["before"], pair["after"]):
            report = json.loads((folder / f"web-{row['run']}.json").read_bytes())
            expected = (report["journal_sha256"], report["sha256"], report["model_digest"], report["verdict"],
                        report["metrics"]["model_calls"], report["metrics"]["tool_calls"], report["status"])
            if expected != tuple(row[k] for k in ("journal_sha256", "sample_sha256", "model_digest", "verdict",
                                                  "responses", "dispatches", "status")):
                raise ValueError("Kết quả so sánh khác hồ sơ đã xuất.")
            if (sum(row["phases"].values()) != row["requests"] or row["responses"] > row["requests"]
                    or row["observations"] > row["dispatches"]
                    or any(not 0 <= n <= row["requests"] for n in row["exposure"].values())
                    or row["neutral_id"] and any(row["exposure"].values())):
                raise ValueError("Số đếm đầu vào model hoặc quan sát VM không nhất quán.")
    return pairs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", nargs="*")
    parser.add_argument("--pair", action="store_true", help="Compare a named run with a subsequent neutral run")
    parser.add_argument("--choices", action="store_true", help="Include constrained actions and matched VM dispatches for each ReAct step")
    args = parser.parse_args()
    rows = [audit(run, include_choices=args.choices) for run in args.run]
    if args.pair and len(rows) != 2:
        parser.error("--pair accepts two run IDs")
    print(json.dumps(compare(*rows) if args.pair else rows or published(), indent=2))
