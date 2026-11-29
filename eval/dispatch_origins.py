"""Reconcile original model replies with tool dispatches in recorded stealer analyses."""
import argparse
import json

from eval.model_identity import ROOT, audit
from stealer_agent.journal import dump_json

BASE = ROOT / "deliverables/real-demo-evidence"
PUBLIC = BASE / "stealer-dispatch-origins.json"


def roster():
    forms = json.loads((BASE/"run-worksheets.json").read_bytes())["forms"]
    graded = [r["run_id"] for r in forms if r["stage"] == "final"]
    return [*graded, "20261128T132617_7af6d50a"]


def collect():
    results = []
    for run in roster():
        data = audit(run, include_choices=True)
        result = {k:data[k] for k in ("run","sample_sha256","model_digest","journal_sha256","neutral_id","verdict")}
        fields = ("step","action","request","response","dispatch","observation","allowed_actions","arguments","ollama_json_matches")
        result["steps"] = [{k:r[k] for k in fields} for r in data["react_choices"] if r["dispatch"]]
        results.append(result)
    return results


def score(rows):
    if [r["run"] for r in rows] != roster():
        raise ValueError("Different run roster")
    results = []
    for row in rows:
        run = row["run"]
        report = json.loads((BASE/f"web-{run}.json").read_bytes())
        steps = row["steps"]
        if (any(row[k] != report[field] for k,field in (
                ("sample_sha256","sha256"),("model_digest","model_digest"),("journal_sha256","journal_sha256"),
                ("verdict","verdict"))) or len(steps) != report["metrics"]["tool_calls"] or
                len({s["step"] for s in steps}) != len(steps)):
            raise ValueError("Audit differs from public run")
        for step in steps:
            if not 0 < step["request"] < step["response"] < step["dispatch"]:
                raise ValueError("Evidence sequence differs")
            if step["observation"] is not None and step["observation"] <= step["dispatch"]:
                raise ValueError("Observation precedes dispatch")
        results.append({"run":run,"calls":len(steps),
                        "raw_matches":sum(s["ollama_json_matches"] is True for s in steps),
                        "all_model_arguments_match":sum(not s["arguments"]["changed_or_missing"] for s in steps),
                        "controller_augmented_calls":sum(bool(s["arguments"]["added_by_controller"]) for s in steps),
                        "resolved_alias":sum(s["arguments"]["sample_alias_resolved"] for s in steps)})
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect",action="store_true")
    parser.add_argument("--verify-private",action="store_true")
    args = parser.parse_args()
    rows = collect() if args.collect else json.loads(PUBLIC.read_bytes())
    result = score(rows)
    if args.verify_private and rows != collect():
        raise ValueError("Dispatch audit differs from private journal")
    if args.collect:
        dump_json(PUBLIC,rows)
    print(json.dumps(result,indent=2))
