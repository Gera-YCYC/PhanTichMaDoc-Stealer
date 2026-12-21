"""Re-score the same historical claims with an extra citation check, without inferring a new verdict."""
import argparse
from collections import Counter
import json

from eval.score_public_batch import metrics
from eval.vm_input_runs import require
from eval.web_v5_review import (
    EVIDENCE, FIELD_REVIEW, LABELS, PROFILES, REVIEW, ROOT, WRITER_REVIEW, checked_review, digest, read, score,
)
from stealer_agent.claim_qualifiers import NOTES, unsupported_detail
from stealer_agent.journal import dump_json


OUT = EVIDENCE / "claim-qualifiers.json"
REVIEWS = (REVIEW, WRITER_REVIEW, FIELD_REVIEW)


def screen(case):
    report = read(ROOT / "runs" / case["run"] / "report.private.json")["analysis"]
    kept = {row["id"]: row for row in case["claims"] if row["kept"]}
    require(set(kept) == {claim["id"] for claim in report["claims"]}, "Report differs from graded selection")
    result = []
    for claim in report["claims"]:
        reason = unsupported_detail(claim)
        if reason:
            result.append({"id": claim["id"], "signature": kept[claim["id"]]["signature"], "reason": reason})
    return result


def compare(review, decisions):
    require(decisions.keys() == review["cases"].keys(), "Missing or unknown case")
    retained = []
    lost = {}
    counts = Counter()
    for name, case in review["cases"].items():
        kept = {row["id"]: row for row in case["claims"] if row["kept"]}
        for decision in decisions[name]:
            row = kept.pop(decision["id"], None)
            require(row and decision["signature"] == row["signature"] and decision["reason"] in NOTES,
                    "Unknown, duplicate or altered removal")
        retained.extend(kept.values())
        if PROFILES[name]:
            units = {u["id"]: u for u in read(PROFILES[name])["units"]}
            current = score(list(kept.values()), units)
            before = review["scores"][name]["final"]["matched"]
            lost[name] = sorted(set(before) - set(current["matched"]))
            counts.update({key: current["atomic"][key] for key in (*LABELS, "missed")})
    return {**score(retained, {}), "atomic": metrics(counts), "lost_units": lost}


def audit(*, private=False, record=False):
    require(private or not record, "Recording requires verified local journals")
    # The most recent review also verifies the full chain of previous grade donors.
    checked_review(private=private, field=True)
    saved = {} if record else read(OUT)
    result = {"scope": "Retrospective filter on development claims; overlapping cases, no new model call or verdict",
              "filter_sha256": digest(ROOT / "stealer_agent/claim_qualifiers.py"), "cohorts": {}}
    for path in REVIEWS:
        review = read(path)
        if private:
            decisions = {name: screen(case) for name, case in review["cases"].items()}
        else:
            decisions = saved["cohorts"][path.name]["removed"]
        result["cohorts"][path.name] = {
            "review_sha256": digest(path), "removed": decisions,
            "before": review["scores"]["final"], "after": compare(review, decisions),
        }
    if record:
        require(not OUT.exists(), "Existing measurement. Run without --record to verify.")
        dump_json(OUT, result)
    else:
        require(result == saved, "Stored filter study differs from replay")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-private", action="store_true", help="Check journals and recompute each removal")
    parser.add_argument("--record", action="store_true", help="Write initial redacted receipt")
    args = parser.parse_args()
    data = audit(private=args.verify_private, record=args.record)
    print(data["scope"])
    for name, cohort in data["cohorts"].items():
        print(name, json.dumps({stage: cohort[stage] for stage in ("before", "after")}))
