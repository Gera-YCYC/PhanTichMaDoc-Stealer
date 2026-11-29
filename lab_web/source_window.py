"""Trace source coordinates from VM observations into recorded authoring messages."""
from collections import Counter
from hashlib import sha256
import re

from eval.web_report_exposure import request_windows
from stealer_agent.investigation import CODE, excerpt
from stealer_agent.journal import verified_entries
from stealer_agent.redaction import redact_document
from .cases import directory, trusted_report


PHASES = {"card_generate", "operation_review", "technique_review", "flow_review"}


def displayed(line):
    # Keep the local view short and hide destinations even in unquoted disassembly.
    if re.search(r"(?:https?|ftp)://|[\w.+-]+@[\w.-]+|\b(?:\d{1,3}\.){3}\d{1,3}\b", line, re.I):
        return "⟦dòng có địa chỉ đã ẩn⟧"
    safe, _ = redact_document(excerpt(line))
    return safe


def inspect_requests(events, eid, lines, wanted):
    exposed, receipts, unsupported = set(), [], []
    other = Counter()
    inspected = 0
    for index, event in enumerate(events):
        if event["event"] != "model_request":
            continue
        phase = event.get("phase", "unknown")
        if phase not in PHASES:
            other[phase] += 1
            continue
        try:
            window, = request_windows([event], eid, lines, include_flow=True)
        except (KeyError, TypeError, ValueError, AttributeError, IndexError):
            unsupported.append(event["sequence"])
            continue
        inspected += 1
        found = window & wanted
        if found:
            exposed.update(found)
            following = events[index+1] if index+1 < len(events) else {}
            paired = (following.get("event") == "model_response" and following.get("phase") == phase
                      and following.get("step") == event.get("step"))
            receipts.append({"sequence":event["sequence"], "phase":phase, "lines":sorted(found),
                             "messages_sha256":event["messages_sha256"],
                             "response_sequence":following["sequence"] if paired else None})
    return {"inspected":inspected, "unsupported":unsupported, "other_phases":dict(other),
            "requests":receipts, "rows":[
                {"line":n, "observed":n in lines, "text":displayed(lines[n]) if n in lines else None,
                 "in_authoring":True if n in exposed else (None if unsupported or not inspected else False)}
                for n in sorted(wanted)]}


def lookup(data):
    if set(data) != {"run", "eid", "start", "end"}:
        raise ValueError("Chọn lượt, nguồn và khoảng dòng.")
    run, eid, start, end = (data[k] for k in ("run", "eid", "start", "end"))
    if (type(start) is not int or type(end) is not int or not 1 <= start <= end <= 100_000_000
            or end-start >= 12 or not isinstance(eid, str)):
        raise ValueError("Mỗi lần tra từ 1 đến 12 dòng liên tiếp.")
    report = trusted_report(run)
    raw = (directory(run)/"events.jsonl").read_bytes()
    events = list(verified_entries(raw.splitlines()))
    terminal = events[-1].get("result", {}) if events and events[-1]["event"] == "run_finished" else {}
    if (terminal.get("run_id") != run or terminal.get("sample_sha256") != report["sample_sha256"]
            or terminal.get("sample") != report["sample"]
            or terminal.get("model", {}).get("digest") != report["model"]["digest"]):
        raise ValueError("Nhật ký và báo cáo không thuộc cùng lượt, mẫu và model.")
    wanted = set(range(start, end+1))
    lines, digests, vm_events = {}, set(), {}
    for event in events:
        if event["event"] != "observation":
            continue
        obs = event["model_visible"]
        if obs["sample_sha256"] != report["sample_sha256"]:
            raise ValueError("Mẫu trong nhật ký không khớp báo cáo.")
        if obs["evidence_id"] == eid and obs["tool"] in CODE and obs["status"] == "ok":
            original = event["raw"]
            if not all(original.get(k) == obs[k] for k in ("evidence_id","output_sha256","tool","sample_sha256","status")):
                raise ValueError("Định danh kết quả VM và chứng cứ chiếu vào agent khác nhau.")
            digests.add(obs["output_sha256"])
            raw_rows = {r["line"] for r in original["lines"]}
            for n in raw_rows & wanted:
                vm_events.setdefault(n, []).append(event["sequence"])
            for row in obs["lines"]:
                n, text = row["line"], row["text"]
                if n not in raw_rows or lines.setdefault(n, text) != text:
                    raise ValueError("Dòng chứng cứ đã thay đổi trong cùng nguồn.")
    if len(digests) != 1 or not lines:
        raise ValueError("Không xác minh được nguồn chứng cứ thuộc lượt đã chọn.")
    result = inspect_requests(events, eid, lines, wanted)
    for row in result["rows"]:
        row["projected"] = row.pop("observed")
        row["vm_sequences"] = vm_events.get(row["line"], [])
        row["observed"] = bool(row["vm_sequences"])
    return {"run":run, "eid":eid, "sample_sha256":report["sample_sha256"], "output_sha256":digests.pop(),
            "journal_sha256":sha256(raw).hexdigest(), **result}
