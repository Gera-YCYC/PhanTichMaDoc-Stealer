"""Read-only source lookup plus a separately journaled local-model review of an existing case."""
import json
from hashlib import sha256
from uuid import uuid4

from stealer_agent.grounding import validate_report
from stealer_agent.contracts import REPORT_SCHEMA
from stealer_agent.journal import Journal, canonical, record_model_request, verify_journal
from stealer_agent.sample_binding import SampleBinding
from stealer_agent.telemetry import available_memory_bytes
from stealer_agent.transport import OllamaClient
from stealer_agent.uri_evidence import ANSWER, pending_sites, request, review, sites, supported
from .cases import directory, records_for, trusted_report


def inputs(run):
    records = records_for(run)
    parent = trusted_report(run)
    analysis = parent["analysis"]
    accepted = list(analysis["claims"])
    claims = accepted + [r["claim"] for r in analysis.get("rejected_claims", [])]
    return records, parent, claims, accepted


def generate(run, cfg):
    records, parent, claims, accepted = inputs(run)
    original_count = len(claims)
    digest = parent["sample_sha256"]
    if (len(claims) >= REPORT_SCHEMA["properties"]["claims"]["maxItems"]
            or not any(pending_sites(sites(records, digest), accepted))):
        raise ValueError("Không còn chỉ dấu mới hoặc báo cáo đã đủ số nhận định tối đa.")
    model = OllamaClient(cfg)
    meta = model.inspect()
    if meta["digest"] != parent["model"]["digest"]:
        raise ValueError("Cần đúng phiên bản model của lượt gốc.")
    folder = directory(run)
    dest = folder / "uri-reviews" / uuid4().hex
    log = Journal(dest, sample_binding=SampleBinding(parent["sample"]))
    log.append("uri_review_started", run=run, sample_sha256=digest, model=meta["digest"], review_input="vm_lines_api",
               parent_sha256=sha256((folder / "events.jsonl").read_bytes()).hexdigest())

    def infer(messages, schema, phase, evidence):
        free = available_memory_bytes()
        if free is not None and free < cfg.get("minimum_free_ram_mb", 256) * 1024**2:
            raise ValueError("RAM khả dụng dưới ngưỡng của lab.")
        record_model_request(log, step=log.sequence+1, phase=phase, messages=messages, schema=schema, evidence=evidence)
        answer, usage = model.chat(messages, schema)
        log.append("model_response", phase=phase, action=answer, metrics=usage)
        return answer

    decisions = review(records, digest, infer, log, claims, accepted)
    added = claims[original_count:]
    checked = validate_report({"verdict":"inconclusive","verdict_claim_ids":[],
                               "claims":added,"limitations":[]}, records, digest)
    if checked["claims"] != added:
        raise ValueError("Trích dẫn IOC không vượt qua bước kiểm nguồn.")
    log.append("uri_review_finished", decisions=len(decisions), additions=[c["id"] for c in added])
    return checked_trial(log.path, run, records, parent)


def latest(folder, run, records, parent):
    paths = sorted((folder/"uri-reviews").glob("*/events.jsonl"), key=lambda p:p.stat().st_mtime_ns, reverse=True)
    for path in paths:
        raw = path.read_bytes()
        if not raw.endswith(b"\n"):
            continue
        events = [json.loads(line) for line in raw.splitlines()]
        if not events or events[-1]["event"] != "uri_review_finished":
            continue
        return checked_trial(path, run, records, parent)
    return None


def check_exchange(req, response, decision, bound, records, mode):
    answer = response["action"]
    site = decision["site"]
    if (req["phase"] != "relative_uri_review" or response["phase"] != req["phase"]
            or req["messages_sha256"] != sha256(canonical(req["messages"])).hexdigest()
            or req["schema_sha256"] != sha256(canonical(req["schema"])).hexdigest()):
        raise ValueError("Nội dung yêu cầu model đã thay đổi.")
    try:
        parsed = json.loads(response["metrics"]["raw_response"])
    except ValueError:
        parsed = None
    if not isinstance(parsed, dict):
        if not isinstance(answer, dict) or set(answer) != {"_parse_error"}:
            raise ValueError("Phản hồi lỗi được trình bày như kết quả đã đọc.")
    elif parsed != answer:
        raise ValueError("Kết quả khác phản hồi gốc của Ollama.")
    matches = mode != "pilot" and supported(site, answer)
    if (site not in bound or decision["answer"] != answer
            or bool(decision["claim"]) != matches):
        raise ValueError("Câu trả lời về URI khác nguồn đã kiểm.")
    if mode != "pilot":
        eid = site["evidence_id"]
        lines = [{"line":n, "text":records[eid]["line_map"][n]}
                 for n in range(site["literal_line"], site["argument_line"] + 1)]
        if (req["schema"] != ANSWER or len(req["messages"]) != 2
                or (mode == "vm_lines_api" and req["messages"] != request(lines))
                or req["messages"][1] != {"role":"user", "content":json.dumps(lines)}
                or req["evidence"] != [{"evidence_id":eid, "tool":"decompile_dotnet", "status":"ok", "lines":lines}]):
            raise ValueError("Các dòng gửi cho model khác kết quả ILSpy của lượt gốc.")


def checked_trial(path, run, records, parent):
    verify_journal(path)
    events = [json.loads(line) for line in path.read_bytes().splitlines()]
    folder = path.parents[2]
    first, last = events[0], events[-1]
    if (first["event"] != "uri_review_started" or first["run"] != run
            or first["sample_sha256"] != parent["sample_sha256"] or first["model"] != parent["model"]["digest"]
            or first["parent_sha256"] != sha256((folder/"events.jsonl").read_bytes()).hexdigest()):
        raise ValueError("Phụ lục URI thuộc nguồn khác.")
    if (last["event"] != "uri_review_finished" or not 0 <= last["decisions"] <= 2
            or [e["event"] for e in events[1:-1]] !=
            ["model_request", "model_response", "relative_uri_review"] * last["decisions"]):
        raise ValueError("Phụ lục URI thiếu cặp yêu cầu và phản hồi.")
    decisions = events[3:-1:3]
    bound = sites(records, parent["sample_sha256"])
    seen = set()
    mode = first.get("review_input", "pilot")
    if mode not in {"pilot", "vm_lines", "vm_lines_api"}:
        raise ValueError("Phiên bản phiếu đọc URI chưa được hỗ trợ.")
    for req, response, decision in zip(events[1:-1:3], events[2:-1:3], decisions, strict=True):
        value = decision["site"]["value"]
        if value in seen:
            raise ValueError("Chỉ dấu lặp trong cùng phụ lục.")
        check_exchange(req, response, decision, bound, records, mode)
        seen.add(value)
    if len(decisions) != last["decisions"] or [d["claim"] for d in decisions if d["claim"]] != last["additions"]:
        raise ValueError("Số nhận định trong phụ lục URI không khớp.")
    visible = []
    for d in decisions:
        a = d["answer"]
        fields = {k:a[k] if a.get(k) in ANSWER["properties"][k]["enum"] else None
                  for k in ("form", "role", "host")}
        lines = [a.get(k) for k in ("literal_line", "argument_line")]
        visible.append({"site":d["site"], "claim":d["claim"], **fields,
                        "reported_lines":[n if type(n) is int and 0 <= n <= 10_000_000 else None for n in lines],
                        "literal_matches":a.get("literal") == d["site"]["value"]})
    return {"id":path.parent.name, "journal_tip":last["sha256"], "model_calls":len(decisions),
            "review_input":mode, "decisions":visible}
