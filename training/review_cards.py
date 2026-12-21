"""Build private, unlabelled claim-review candidates from verified local VM journals."""
from hashlib import sha256
import json
import re

from jsonschema import Draft202012Validator

from lab_web.cases import directory, records_for, trusted_report
from lab_web.claim_origin import exchanged
from stealer_agent.evidence_cards import REVIEW_PROMPT, REVIEW_SCHEMA
from stealer_agent.journal import canonical, verified_entries
from stealer_agent.redaction import redact_document
from stealer_agent.security import INJECTION, SECRET


TASK = "card_review"
ADDRESS = re.compile(r"(?:https?|ftp)://|[\w.+-]+@[\w.-]+|\b(?:\d{1,3}\.){3}\d{1,3}\b|(?:ghp_|github_pat_)\w{20,}", re.I)
SCHEMA = Draft202012Validator(REVIEW_SCHEMA)
# All three deployed templates share the original static claim-review instructions.
BASE_PROMPT = REVIEW_PROMPT.split("\nFor IOC candidates,")[0]
TEMPLATES = (BASE_PROMPT, REVIEW_PROMPT.split("\nReject any claim")[0], REVIEW_PROMPT)


def known_template(text):
    return any(text == prompt or text.startswith((prompt + "\nTrusted API reference", prompt + "\nParser operations",
                                                 prompt + "\nThis excerpt is pycdas bytecode"))
               for prompt in TEMPLATES)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(canonical(data)).hexdigest()


def sensitive(value):
    cleaned, audit = redact_document(value)
    text = json.dumps(value, ensure_ascii=False)
    return bool(audit["scan_truncated"] or cleaned != value or SECRET.search(text)
                or ADDRESS.search(text) or INJECTION.search(text))


def verify_source(claim, payload, request, records, sample):
    """Tie every numbered line, its section boundaries and its artifact to the projected VM rows."""
    groups = request["evidence"]
    require(len(groups) == 1 and groups[0]["status"] == "ok", "Thiếu nguồn công cụ.")
    group = groups[0]
    source = records[group["evidence_id"]]
    require(source["tool"] == group["tool"] and source["sample_sha256"] == sample
            and source["status"] == "ok", "Nguồn công cụ khác mẫu.")
    refs, lines, sections = [], [], []
    for i, ref in enumerate(claim["evidence"], 1):
        start, end = ref["line"], ref["end_line"]
        require(ref["evidence_id"] == group["evidence_id"] and 1 <= start <= end < start + 40,
                "Khoảng dòng bị thay đổi.")
        rows = [{"line": n, "text": source["line_map"][n]} for n in range(start, end + 1)]
        require("\n".join(row["text"] for row in rows) == ref["quote"], "Trích dẫn khác nguồn.")
        lines.extend(rows)
        sections.append(f"SECTION {i} original lines {start}-{end}\n" +
                        "\n".join(f"{r['line']} | {r['text']}" for r in rows))
        refs.append({"artifact_sha256": source["output_sha256"], "line_start": start, "line_end": end})
    require(refs and lines == group["lines"] and payload["code"] == "\n\n".join(sections),
            "Các dòng Qwen nhận khác trích dẫn.")
    return refs


def review_pairs(log):
    """Only pair completed, guarded standard reviews. Ignore other phases and extended schemas."""
    claim = request = response = None
    for event in log:
        kind = event["event"]
        if kind == "card_claim_proposed":
            require(claim is None, "Thiếu bước duyệt trước đó.")
            claim = event["claim"]
        elif kind == "model_request" and event.get("phase") == TASK:
            require(claim is not None and request is None, "Yêu cầu duyệt bị lặp.")
            request = event
        elif kind == "model_response" and event.get("phase") == TASK:
            require(request is not None and response is None, "Thiếu yêu cầu duyệt.")
            response = event
        elif kind == "card_claim_review":
            require(claim and claim["id"] == event["claim_id"] and request and response,
                    "Lệch thứ tự nhận định trong nhật ký.")
            if request.get("schema") == REVIEW_SCHEMA and request.get("guard_enabled") is True:
                pair = exchanged(request, response)
                require(pair and digest(request["messages"]) == request["messages_sha256"]
                        and digest(request["schema"]) == request["schema_sha256"], "Dữ liệu duyệt bị thay đổi.")
                _, _, payload, original = pair
                require(original == event["check"] and SCHEMA.is_valid(original), "Phản hồi gốc khác nhật ký.")
                yield claim, request, payload, original
            claim = request = response = None
    require(claim is None and request is None and response is None, "Thiếu phản hồi cuối.")


def candidates(run):
    """Return the exact prompt separately from historical answers. Neither is a training label."""
    report = trusted_report(run)
    require(report["model"]["tag"] == "qwen3:8b" and report["status"].startswith("completed")
            and report["evidence_kind"] in {"real-public-malware-local-slm-vm", "upstream-source-control-local-slm-vm",
                                           "signed-clean-control-local-slm-vm", "unlabelled-vm-input"},
            "Chọn lượt Qwen3 8B hoàn tất trên tệp trong VM.")
    records = records_for(run)
    with (directory(run) / "events.jsonl").open(encoding="utf8") as stream:
        log = list(verified_entries(stream))
    last = log[-1]
    sample = report["sample_sha256"]
    require(last["event"] == "run_finished" and last["result"]["sample_sha256"] == sample
            and last["result"]["model"]["digest"] == report["model"]["digest"]
            and log[0]["config"].get("think") is False, "Lượt này khác cấu hình Qwen3 cần duyệt.")
    result = {}
    for claim, request, payload, original in review_pairs(log):
        messages = request["messages"]
        if len(messages) != 2 or not known_template(messages[0]["content"]):
            continue
        fields = {"claim", "code", "parser_operations"}
        metadata = {"kind", "value", "technique_id"}
        require(all(set(m) == {"role", "content"} for m in messages)
                and [m["role"] for m in messages] == ["system", "user"]
                and set(payload) in (fields, fields | metadata)
                and payload["claim"] == claim["text"]
                and all(payload[k] == claim[k] for k in metadata if k in payload),
                "Nội dung nhận định khác yêu cầu gốc.")
        refs = verify_source(claim, payload, request, records, sample)
        cid = claim["id"]
        require(cid not in result and re.fullmatch(r"C[1-9]\d{0,2}", cid), "Trùng mã nhận định.")
        identity = {"run": run, "claim_id": cid, "journal_tip": last["sha256"],
                    "source_evidence": refs, "sample_sha256": sample, "prompt_sha256": request["messages_sha256"]}
        result[cid] = {**identity, "id": digest(identity), "task": TASK, "prompt_messages": messages,
                       "excluded": sensitive(payload) or sensitive(messages[0]["content"]),
                       "observed": original}
    return result


def check_review_record(row):
    messages = row["prompt_messages"]
    answer = row["completion"]
    require(len(messages) == 2 and [m["role"] for m in messages] == ["system", "user"]
            and known_template(messages[0]["content"]) and digest(messages) == row["prompt_sha256"],
            "Yêu cầu duyệt khác phiên bản được ký.")
    payload = json.loads(messages[1]["content"])
    require(isinstance(payload, dict) and payload.get("claim") and payload.get("code")
            and SCHEMA.is_valid(answer) and answer["reason"].strip(), "Thiếu câu, đoạn trích hoặc kết quả duyệt.")
    require(not any(sensitive(v) for v in (payload, messages[0]["content"], answer)), "Dữ liệu cần che thêm.")
    require(row["review"]["answer_sha256"] == digest(answer), "Câu trả lời khác bản được duyệt.")
