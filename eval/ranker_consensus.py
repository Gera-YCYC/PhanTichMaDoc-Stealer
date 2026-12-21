"""Measure retrieval on archived VM searches and held-out source vectors."""
import argparse
from copy import deepcopy
from pathlib import Path

from eval.ranker_vm_study import OUTPUT as VM_RECEIPT, audit, coverage
from eval.vm_input_runs import require
from eval.web_v5_review import EVIDENCE, FIELD_REVIEW, ROOT, digest, read
from lab_web.ranker_study import source_study
from stealer_agent import ranker_policy
from stealer_agent.journal import dump_json
from training.call_ranking import flatten
from training.source_ranker import DATA, PLAN, checked_groups
from training.train_ranker import probability
from vm_tools.code_search import load_model

OUTPUT = EVIDENCE / "ranker-consensus.json"
MODES = ("deployed", "candidate", "consensus")


def locations(rows, model):
    """Apply the runtime score, tie break and two distinct context centers to saved vectors."""
    def order(row):
        score = probability(row, model["weights"], model["bias"])
        return -round(score, 6), row["line"]

    ranked = sorted(rows, key=order)
    first = ranked[0]["line"]
    for row in ranked[1:]:
        if abs(row["line"] - first) > 18:
            return [first, row["line"]]
    return [first]


def clean_scores(study):
    models = {"deployed": load_model(), "candidate": ranker_policy.candidate_model(ROOT)}
    groups = checked_groups(read(PLAN), DATA)
    results = {}
    for split in ("validation", "test"):
        scores = {name: {"first": 0, "either": 0, "gained": 0, "lost": 0} for name in MODES}
        count = switched = 0
        for group in groups:
            if group["split"] != split:
                continue
            rows = list(flatten([group]))
            picks = {name: locations(rows, model) for name, model in models.items()}
            selected = ranker_policy.choose(picks["deployed"], picks["candidate"])
            picks["consensus"] = picks[selected]
            switched += selected == "candidate"
            count += 1
            positives = {row["line"] for row in rows if row["label"]}
            baseline = picks["deployed"][0] in positives
            for mode, anchors in picks.items():
                hit = anchors[0] in positives
                scores[mode]["first"] += hit
                scores[mode]["either"] += bool(positives.intersection(anchors))
                scores[mode]["gained"] += hit and not baseline
                scores[mode]["lost"] += baseline and not hit
        published = study["metrics"][split]["all"]
        require(count == published["queries"] and all(
            scores[m]["first"] == published["scores"][m]["hits"] for m in models
        ), "Mismatch with original source test")
        results[split] = {"queries": count, "candidate_selected": switched, "scores": scores}
    return results


def replay(vm):
    """Choose one complete observation per query, then score against reference lines."""
    review = read(FIELD_REVIEW)
    cases = {}
    for name, original in vm["cases"].items():
        case = deepcopy(original)
        steps = []
        for query in case["searches"]:
            choice = ranker_policy.choose(query["deployed"]["anchors"], query["candidate"]["anchors"])
            if choice == "candidate":
                steps.append(query["step"])
            query["candidate"] = query[choice]
        combined = coverage(name, case, review)
        prior = vm["summary"][name]
        row = {"run": case["run"], "searches": combined["searches"], "candidate_steps": steps,
               "changed_windows": combined["changed_windows"]}
        if "total" in combined:
            row["total"] = combined["total"]
            row["scores"] = {}
            for mode in MODES:
                source = combined if mode == "consensus" else prior
                key = "deployed" if mode == "deployed" else "candidate"
                score = source[key]
                row["scores"][mode] = {"found": score["found"], "unique_rows": score["unique_rows"]}
                if mode != "deployed":
                    for metric in ("gained", "lost", "lost_previously_reported", "earlier", "later"):
                        row["scores"][mode][metric] = source[metric]
        cases[name] = row
    return cases


def provenance(study):
    require(study["model_sha256"] == ranker_policy.CANDIDATE_SHA
            and study["deployed_sha256"] == ranker_policy.BASELINE_SHA, "Ranker checkpoint mismatch")
    return {"vm_sha256": digest(VM_RECEIPT), "vectors_sha256": study["rows_sha256"],
            "deployed_sha256": study["deployed_sha256"], "candidate_sha256": study["model_sha256"],
            "policy_sha256": digest(Path(ranker_policy.__file__)), "evaluation_sha256": digest(Path(__file__))}


def evaluate(*, private=False):
    vm = audit(private=private)
    study = source_study()
    return {"scope": "Retrospective selection on development searches. No new agent run or verdict.",
            "inputs": provenance(study), "clean": clean_scores(study), "cases": replay(vm)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-private", action="store_true", help="Compare saved searches to local logs")
    parser.add_argument("--record", action="store_true", help="Write the first checked result")
    args = parser.parse_args()
    require(not args.record or not OUTPUT.exists(), "An experiment already exists")
    result = evaluate(private=args.verify_private)
    if args.record:
        dump_json(OUTPUT, result)
    else:
        require(result == read(OUTPUT), "Recomputed scores differ from the saved experiment")
    print(result["scope"])
    for name, case in result["cases"].items():
        print(name, "candidate steps", case["candidate_steps"])
        if "total" in case:
            print("  Coverage", [case["scores"][m]["found"] for m in MODES], "of", case["total"])
    for split, data in result["clean"].items():
        print(split, data["candidate_selected"], "switches,", data["scores"])


if __name__ == "__main__":
    main()
