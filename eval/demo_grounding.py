"""Replay the current citation checks on the kept demo claims. Never rescore a verdict."""
import argparse
import json

from eval.vm_input_runs import require
from eval.web_report_exposure import events, reconstruct
from eval.web_v5_review import EVIDENCE, ROOT, digest, metrics, read, score
from stealer_agent.grounding import validate_report
from stealer_agent.journal import dump_json
from stealer_agent.path_roles import REASON


RECEIPT = EVIDENCE / "demo-grounding.json"
SOURCE = EVIDENCE / "demo-review.json"
MODULES = ("grounding", "claim_qualifiers", "copy_source", "path_roles", "archive_order",
           "operation_context", "writer_destinations")


def identity():
    return {"source_sha256": digest(SOURCE),
            "checks": {name: digest(ROOT / "stealer_agent" / (name + ".py")) for name in MODULES}}


def replay(trial):
    run = trial["run"]
    log = events(run)
    require(digest(ROOT / "runs" / run / "events.jsonl") == trial["journal_sha256"]
            and log[-1]["event"] == "run_finished", "Different demo journal")
    report = log[-1]["result"]
    require(report["sample_sha256"] == trial["sha256"] and report["run_id"] == run,
            "Different demo input")
    original = {k: report["analysis"][k] for k in ("verdict", "verdict_claim_ids", "claims", "limitations")}
    checked = validate_report(original, reconstruct(log), trial["sha256"])
    rejected = []
    for item in checked["rejected_claims"]:
        claim = item["claim"]
        entry = {"id": claim["id"], "reasons": item["reasons"]}
        if "path_conflict" in item:
            conflict = item["path_conflict"]
            entry["remove_line"] = conflict["remove_line"]
            entry["archive_line"] = conflict["archive_line"]
            # Provide a precise jump to the independent archive citation, if available.
            entry["archive_claim"] = next((row["id"] for row in checked["claims"]
                if any(ref["evidence_id"] == conflict["evidence_id"] and
                       ref["line"] == ref.get("end_line", ref["line"]) == conflict["archive_line"]
                       for ref in row["evidence"])), None)
        rejected.append(entry)
    return {"rejected": rejected, "cited_by_verdict": [
        row["id"] for row in rejected if row["id"] in original["verdict_claim_ids"]]}


def capture(data):
    trials = [*data["attempts"][:2], data["dotnet"]]
    return {**identity(), "runs": {trial["run"]: replay(trial) for trial in trials}}


def checked_receipt(data, private):
    receipt = read(RECEIPT)
    require({key: receipt[key] for key in ("source_sha256", "checks")} == identity()
            and receipt["runs"].keys() == data["cases"].keys(), "Different grounding code, reports or cohort")
    if private:
        require(capture(data) == receipt, "Different decisions on the recorded VM observations")
    return receipt["runs"]


def reviewed_scores(decision, kept, units):
    ids = {row["id"] for row in decision["rejected"]}
    require(len(ids) == len(decision["rejected"]) and ids <= kept.keys()
            and set(decision["cited_by_verdict"]) <= ids, "Unknown or duplicate rejection")
    for row in decision["rejected"]:
        if REASON in row["reasons"]:
            require(any(a <= row["remove_line"] <= b for a, b in kept[row["id"]]["spans"]),
                    "Removal outside original citation")
            anchor = row["archive_claim"]
            if anchor is not None:
                require(anchor in kept and anchor not in ids and
                        [row["archive_line"], row["archive_line"]] in kept[anchor]["spans"],
                        "Different archive citation")
    return {**decision, "score": score([row for key, row in kept.items() if key not in ids], units)}


def paired_scores(python, dotnet):
    """Pool counts for one attempt per input, leaving both Python attempts visible."""
    def pool(a, b):
        require(set(a["matched"] + a["missed"]).isdisjoint(b["matched"] + b["missed"]),
                "Overlapping reference units across files")
        return metrics({key: a["atomic"][key] + b["atomic"][key]
                        for key in ("correct", "incorrect", "unsupported", "missed")})

    return {"python": python["run"], "dotnet": dotnet["run"],
            "original": pool(python["final"], dotnet["final"]),
            "rechecked": pool(python["grounding_replay"]["score"], dotnet["grounding_replay"]["score"])}


if __name__ == "__main__":
    from eval.demo_review import evaluate

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", action="store_true", help="Rebuild from the private lab journals")
    args = parser.parse_args()
    data = read(SOURCE)
    if args.export:
        evaluate(data, private=True)
        dump_json(RECEIPT, capture(data))
    checks = checked_receipt(data, private=True)
    for run, result in checks.items():
        print(run, json.dumps(result))
