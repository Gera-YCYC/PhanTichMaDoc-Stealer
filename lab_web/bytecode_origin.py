"""Identify which parts of a reported bytecode claim came from a recorded model reply."""
import json

from stealer_agent.bytecode_classes import agree, witness


def bind_origins(events, records):
    cards, requests, replies, checks = {}, {}, {}, {}
    for event in events:
        kind = event["event"]
        if kind == "evidence_cards_selected":
            cards = {c["card_id"]:c for c in event["cards"] if c["tool"] == "disassemble_python"}
        elif kind == "model_request" and event.get("phase") == "card_generate":
            if any(ref.get("tool") == "disassemble_python" for ref in event["evidence"]):
                card = json.loads(event["messages"][-1]["content"])["card_id"]
                if card in cards:
                    requests[event["step"]] = card
        elif kind == "model_response" and event.get("phase") == "card_generate":
            card = requests.get(event["step"])
            if card is not None:
                replies[card] = event
        elif kind == "bytecode_class_checked":
            checks[event["card_id"]] = event
        elif kind == "card_claim_proposed" and event["card_id"] in replies:
            key = event["card_id"]
            claim, reply, card = event["claim"], replies[key], cards[key]
            response = reply["action"]
            ref = card["reference"]
            if ref not in claim["evidence"] or ref["evidence_id"] not in records:
                continue
            if check := checks.get(key):
                fact = witness(card, records)
                if (not fact or not check["confirmed"] or check["witness"] != fact
                        or check["evidence_id"] != ref["evidence_id"] or check["answer"] != response
                        or not agree(response, fact) or claim["kind"] != "observation"
                        or claim["text"] != f"The bytecode defines the class {fact['class_name']} with base {fact['base_name']}."):
                    continue
                origin = "checked_relation"
            else:
                candidates = response.get("claims", []) + response.get("supplemental_claims", [])
                if not any(c.get("text") == claim["text"] and c.get("kind") == claim["kind"] for c in candidates):
                    continue
                origin = "model_text"
            record = records[ref["evidence_id"]]
            record.setdefault("claim_origins", {})[claim["id"]] = {
                "origin":origin, "reply":reply["sequence"], "proposal":event["sequence"],
                "check":checks[key]["sequence"] if key in checks else None, "text":claim["text"]}
