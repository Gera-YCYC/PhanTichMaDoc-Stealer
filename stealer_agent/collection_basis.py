"""Ask which reviewed SQLite assertion retrieves an explicitly named credential field."""

import ast
import json
import re
from hashlib import sha256

from jsonschema import Draft202012Validator

from .journal import canonical
from .operation_assertions import catalog
from .operation_context import valid_operations
from .verdict_support import SUPPORT_KEYS

FIELDS = {
    "logins": {"password_value"},
    "credit_cards": {"card_number_encrypted"},
    "cookies": {"encrypted_value"},
}
DISPLAY_FIELDS = {
    "action_url",
    "username_value",
    "value",
    *(f for group in FIELDS.values() for f in group),
}
IDENT = r"[a-z_][a-z_0-9]{0,63}"
SELECT = re.compile(
    rf"SELECT\s+(\*|{IDENT}(?:\s*,\s*{IDENT})*)\s+FROM\s+({IDENT})"
    rf"(?:\s+WHERE\s+{IDENT}\s+IS\s+NOT\s+NULL)?\s*;?",
    re.IGNORECASE | re.ASCII,
)
PHASE = "credential_read_choice"
SYSTEM = (
    "Select at most one claim whose static SQLite operations both select a specifically named credential "
    "field and retrieve the result rows. The available entries are projections of separate retained claims. "
    "Selecting a field without fetching, or fetching unspecified fields, is insufficient. "
    "Return none when no claim qualifies. A match describes a code path; it does not show actual values "
    "were present, file provenance, transmission or malicious intent."
)


def columns(expression):
    if not isinstance(expression, str) or len(expression) > 512:
        return None
    try:
        literal = ast.literal_eval(expression)
    except (SyntaxError, ValueError, RecursionError):
        return None
    match = SELECT.fullmatch(literal.strip()) if isinstance(literal, str) else None
    if not match:
        return None
    selected, table = match.groups()
    fields = [f.strip().lower() for f in selected.split(",")]
    return {
        "table": table.lower() if table.lower() in {*FIELDS, "autofill"} else "other",
        "fields": [f if f in DISPLAY_FIELDS or f == "*" else "other" for f in fields],
    }


def choices(claims, evidence, digest, selected):
    kept = {c["id"]: c for c in claims if c["kind"] == "behavior"}
    entries, _ = catalog(evidence, digest)
    by_fact = {e["fact_id"]: e for e in entries}
    options = []
    for record in evidence.values():
        if record.get("status") != "ok" or record.get("sample_sha256") != digest:
            continue
        facts = valid_operations(record)
        for f in facts:
            op = f["operation"]
            if op not in {"sql_select", "sql_fetchall"} or f["fact_id"] not in by_fact:
                continue
            entry = by_fact[f["fact_id"]]
            cid = selected.get(f["fact_id"])
            claim = kept.get(cid)
            if (
                not claim
                or claim["text"] != entry["text"]
                or claim["evidence"] != entry["evidence"]
            ):
                continue
            query = columns(f["inputs"].get("query_expression"))
            if query is None:
                continue
            spans = f["ranges"]
            # Match the actual query fact on the same cursor and all its binding rows.
            if op == "sql_fetchall" and (
                len(spans) < 2
                or spans[-2]["end_line"] + 1 != spans[-1]["line"]
                or not any(
                    s["operation"] == "sql_select"
                    and s["fact_id"] in by_fact
                    and s["ranges"] == spans[:-1]
                    and s["inputs"] == f["inputs"]
                    for s in facts
                )
            ):
                continue
            options.append(
                {
                    "claim": cid,
                    "operation": op,
                    **query,
                    "fact": f["fact_id"],
                    "eid": f["evidence_id"],
                    "output_sha256": f["output_sha256"],
                    "query": spans[-2 if op == "sql_fetchall" else -1]["line"],
                    "call": spans[-1]["line"],
                }
            )
    return sorted(options, key=lambda item: int(item["claim"][1:]))


def request(options):
    display = [
        {
            "claim": item["claim"],
            "table": item["table"],
            "columns": item["fields"],
            "source_operations": ["execute SELECT", "fetch result rows"]
            if item["operation"] == "sql_fetchall"
            else ["execute SELECT only"],
        }
        for item in options
    ]
    schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["claim"],
        "properties": {"claim": {"enum": ["none", *(i["claim"] for i in options)]}},
    }
    return [
        {
            "role": "system",
            "content": SYSTEM
            + " Read each entry's source_operations. First exclude entries "
            "without 'fetch result rows'. Then exclude wildcard (*) or nonspecific columns. "
            "Return the ID from the entry meeting both conditions, otherwise none.",
        },
        {"role": "user", "content": json.dumps(display)},
    ], schema


def decision(options, answer):
    Draft202012Validator(request(options)[1]).validate(answer)
    chosen = next((i for i in options if i["claim"] == answer["claim"]), None)
    if not chosen:
        return {"choice": "none", "status": "abstained", "witnesses": []}
    valid = chosen["operation"] == "sql_fetchall" and bool(
        FIELDS.get(chosen["table"], set()).intersection(chosen["fields"])
    )
    base = {k: chosen[k] for k in ("eid", "output_sha256", "fact")}
    witnesses = [
        {"part": part, **base, "line": chosen[key]}
        for part, key in (("sensitive_source", "query"), ("read", "call"))
    ]
    return {
        "choice": chosen["claim"],
        "status": "confirmed" if valid else "insufficient",
        "witnesses": witnesses if valid else [],
    }


def reserve(schema, review):
    if review and review["status"] == "confirmed":
        for key in ("verdict_claim_ids", SUPPORT_KEYS[0]):
            prop = schema["properties"][key]
            schema["properties"][key] = {**prop, "maxItems": prop["maxItems"] - 1}


def attach(citations, collection, review):
    added = [review["choice"]] if review["status"] == "confirmed" else []
    return list(dict.fromkeys(citations + added)), list(
        dict.fromkeys(collection + added)
    )


def verify_run(analysis, evidence, digest, selected, events, synthesis):
    if [e["event"] for e in events] != [
        "model_request",
        "model_response",
        "collection_review",
    ] or not synthesis:
        raise ValueError("Thiếu cặp yêu cầu và phản hồi khi chọn câu thu thập.")
    ask, reply, saved = events
    options = choices(analysis["claims"], evidence, digest, selected)
    messages, schema = request(options)
    if (
        ask.get("phase") != PHASE
        or reply.get("phase") != PHASE
        or ask.get("evidence") != []
        or ask["messages"] != messages
        or ask["schema"] != schema
        or ask["step"] != reply["step"]
        or ask.get("messages_sha256") != sha256(canonical(messages)).hexdigest()
        or ask.get("schema_sha256") != sha256(canonical(schema)).hexdigest()
    ):
        raise ValueError("Yêu cầu chọn câu thu thập khác các thao tác VM đã kiểm.")
    if json.loads(reply["metrics"]["raw_response"]) != reply["action"]:
        raise ValueError("Câu được chọn khác JSON gốc của Ollama.")
    role = SUPPORT_KEYS[0]
    reviewed = decision(options, reply["action"])
    expected = {
        **reviewed,
        "options": options,
        "synthesis_citations": synthesis["verdict_claim_ids"],
        "synthesis_collection": synthesis[role],
    }
    if saved["review"] != expected or analysis.get("collection_review") != expected:
        raise ValueError("Biên nhận chọn câu thu thập khác nhật ký.")
    add = [reviewed["choice"]] if reviewed["status"] == "confirmed" else []
    citations = list(dict.fromkeys(expected["synthesis_citations"] + add))
    if (
        analysis["proposed_roles"][role]
        != list(dict.fromkeys(expected["synthesis_collection"] + add))
        or analysis["send_recovery"]["prior_citations"] != citations
    ):
        raise ValueError("Danh sách câu sau khi giữ chỗ khác các quyết định thực.")
    pinned = [d for d in analysis["role_checks"] if d.get("basis") == PHASE]
    if pinned != [
        {
            "role": role,
            "claim": cid,
            "status": "supported_by_review",
            "witnesses": reviewed["witnesses"],
            "basis": PHASE,
        }
        for cid in add
    ]:
        raise ValueError("Dòng căn cứ thu thập khác nguồn của câu đã chọn.")
