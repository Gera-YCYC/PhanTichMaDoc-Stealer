"""Recheck the reporting stages on exact, private exchanges recorded by StealerLab."""
from pathlib import Path
import tempfile

from eval.vm_input_runs import require
from eval.web_report_quality import ROOT, read
from eval.web_report_exposure import events
from scripts.replay_card_report import reconstruct
from stealer_agent.component_identity import assess
from stealer_agent.evidence_cards import create_card_report
from stealer_agent.journal import Journal, canonical


def replay_card_decisions(case, references):
    """Repeat report processing only while every request matches a recorded Qwen exchange."""
    run = case["run"]
    log = events(run)
    report = log[-1]["result"]
    cfg = log[0]["config"]
    trace = [e for e in log if e["event"] in ("model_request", "model_response")
             and e["phase"] != "react"]
    pending = iter(trace)

    def recorded(messages, schema, phase, exposure):
        request, reply = next(pending), next(pending)
        require(request["event"] == "model_request" and reply["event"] == "model_response"
                and request["step"] == reply["step"] and request["phase"] == phase == reply["phase"],
                f"Exchange order changed at {phase}")
        for key, current in (("messages", messages), ("schema", schema), ("evidence", exposure)):
            require(canonical(request[key]) == canonical(current), f"Different {key} at {phase}")
        return reply["action"]

    evidence = reconstruct(log)
    with tempfile.TemporaryDirectory(dir=ROOT / "private") as tmp:
        raw, checked = create_card_report(
            evidence, report["sample_sha256"], recorded, Journal(Path(tmp) / "cards"),
            max_cards=cfg["max_report_cards"], operation_review=cfg["review_operations"],
            # The frozen field cohort predates the separate archive review request.
            archive_review=False,
            # Replay the historical prompts exactly. New filters change the verdict input.
            check_details=False,
            technique_review=cfg["review_techniques"], flow_review=cfg["review_transfer_evidence"],
            recover_sends=cfg.get("recover_send_citations", True), named_readers=any(
                e["event"] == "observation" and e["model_visible"]["tool"] == "decompile_dotnet" for e in log),
        )
    original = report["analysis"]
    component = assess(checked, evidence, report["file_facts"], references, recorded)
    require(component == original["component_assessment"], "Different component assessment")
    verdict = "benign" if component["status"] == "verified_component" else checked["verdict"]
    require(verdict == original["verdict"] and all(checked.get(key) == original.get(key) for key in (
        "verdict_claim_ids", "verdict_support", "verdict_support_missing", "role_checks", "send_recovery"
    )), "Replayed attribution or verdict changed")
    require(next(pending, None) is None, "Unused model response")
    require(raw["claims"] == read(ROOT / "runs" / run / "report.model-raw.json")["claims"],
            "Reconstructed proposals differ")
    kept = {row["id"] for row in case["claims"] if row["kept"]}
    context = checked.get("argument_context_claim_ids", [])
    require(kept.isdisjoint(context) and kept.union(context) == {row["id"] for row in checked["claims"]},
            "Unexpected change outside argument context")
    return {"responses": len(trace) // 2, "retained": len(checked["claims"]),
            "argument_context": context, "verdict": verdict}


def replay_reports(review):
    cases = review["cases"]
    control = events(cases["aspnet"]["run"])[-1]["result"]
    references = [control["analysis"]["component_assessment"]["reference"]]
    return {name: replay_card_decisions(case, references) for name, case in cases.items()}
