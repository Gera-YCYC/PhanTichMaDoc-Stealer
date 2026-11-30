"""Bind report wording to recorded Ollama replies and reviewed, prewritten candidates."""
import json

from stealer_agent.contracts import ATTACK

PHASES = {"card_generate", "operation_review", "technique_review", "flow_review"}
DECISIONS = {"card_claim_proposed", "operation_review_decision", "technique_review_decision", "flow_review_decision"}


def exchanged(req, reply):
    if not req or req["step"] != reply["step"]:
        return None
    try:
        payload = json.loads(req["messages"][-1]["content"])
        raw = json.loads(reply["metrics"]["raw_response"])
    except (KeyError, IndexError, ValueError, TypeError):
        return None
    if raw != reply.get("action") or not isinstance(raw, dict) or not isinstance(payload, dict):
        return None
    return req, reply, payload, raw


def present(refs, request):
    rows = {r["evidence_id"]: {line["line"]: line["text"] for line in r.get("lines", [])}
            for r in request.get("evidence", []) if "evidence_id" in r}
    for ref in refs:
        source = rows.get(ref["evidence_id"], {})
        start, end = ref["line"], ref.get("end_line", ref["line"])
        if end < start or end - start > len(source):
            return False
        lines = [source.get(n) for n in range(start, end + 1)]
        if None in lines or "\n".join(lines) != ref["quote"]:
            return False
    return bool(refs)


def bind(events, terminal, records):
    requests, exchanges = {}, {}
    for event in events:
        kind, phase = event["event"], event.get("phase")
        if kind == "model_request":
            requests[phase] = event
            exchanges.pop(phase, None)
            continue
        if kind == "model_response":
            exchanges[phase] = exchanged(requests.get(phase), event)
            continue
        phase = "card_generate" if kind == "card_claim_proposed" else kind.removesuffix("_decision")
        exchange = exchanges.get(phase)
        if not exchange:
            continue
        req, reply, payload, raw = exchange
        claim = terminal.get(event.get("claim_id"))
        if phase == "card_generate":
            candidate = event["claim"]
            claim = terminal.get(candidate["id"])
            items = raw.get("claims", []) + raw.get("supplemental_claims", [])
            if (not claim or claim != candidate or payload.get("card_id") != event.get("card_id")
                    or not any(item.get("text") == claim["text"] and item.get("kind") == claim["kind"]
                               for item in items if isinstance(item, dict))):
                continue
            origin = "model_text"
        elif phase == "operation_review":
            if not claim or event.get("selected") is not True:
                continue
            matching = [k for k, row in payload.items() if isinstance(row, dict)
                        and row.get("assertion") == claim["text"] and row.get("references") == claim["evidence"]]
            if len(matching) != 1 or raw.get(matching[0]) is not True:
                continue
            origin = "operation_choice"
        elif phase == "flow_review":
            if (not claim or payload.get("claim") != claim["text"] or payload.get("references") != claim["evidence"]
                    or raw != event.get("decision")):
                continue
            origin = "flow_candidate"
        elif phase == "technique_review":
            packet = payload.get("candidate", {})
            tid = event["technique_id"]
            if (raw != event.get("decision") or raw.get("supported") is not True
                    or packet.get("technique") != tid or tid not in ATTACK):
                continue
            matches = [c for c in terminal.values() if c.get("technique_id") == tid
                       and c["evidence"] == packet.get("references")
                       and c["text"] == f"Static evidence supports {tid} ({ATTACK[tid]})."]
            if len(matches) != 1:
                continue
            claim, = matches
            origin = "technique_choice"
        else:
            continue
        if not present(claim["evidence"], req):
            continue
        for ref in claim["evidence"]:
            record = records.get(ref["evidence_id"])
            if record is not None:
                record.setdefault("claim_origins", {}).setdefault(claim["id"], {
                    "text": claim["text"], "origin": origin, "request": req["sequence"],
                    "reply": reply["sequence"], "proposal": event["sequence"], "check": None})
