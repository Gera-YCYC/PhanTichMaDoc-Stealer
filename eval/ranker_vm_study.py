"""Compare the two rankers on frozen VM observations without repeating model inference."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from eval.search_diversity import expand, ranges
from eval.vm_input_runs import require
from eval.web_report_exposure import events, reconstruct, source_id
from eval.web_v5_review import EVIDENCE, FIELD_BATCH, FIELD_REVIEW, PROFILES, ROOT, checked_review, digest, read
from lab_web.ranker_study import source_study
from stealer_agent.journal import canonical, dump_json


OUTPUT = EVIDENCE / "ranker-vm-10k.json"
WORKER = Path(__file__).with_name("ranker_vm_worker.py")
SELECTORS = ("code_search.py", "context_worker.py", "syntax_context.py", "operation_selection.py")
OPTIONS = ("verify_row_use", "verify_staging", "verify_result_at")
ARMS = ("deployed", "candidate")


def session_plan(review, study):
    """Keep queries private. Only send the previously dispatched searches to the guest."""
    plan = {"code": {n: digest(ROOT / "vm_tools" / n) for n in SELECTORS},
            "deployed": study["deployed_sha256"],
            "candidate": read(ROOT / "training/experiments/source-ranker-10k/model.json"), "cases": {}}
    cases = {}
    for name, case in review["cases"].items():
        log = events(case["run"])
        actions = {e["step"]: e for e in log if e["event"] == "action_dispatched"}
        observations = {e["step"]: e["raw"] for e in log if e["event"] == "observation"}
        steps = [step for step, act in actions.items() if act["action"] == "search_evidence"]
        eid = observations[steps[0]]["evidence_id"]
        source = reconstruct(log)[eid]
        if PROFILES[name]:
            require(eid == source_id(read(PROFILES[name]), log), "Different reference source")
        queries = []
        expected = []
        for step in steps:
            args = actions[step]["arguments"]
            raw = observations[step]
            require(set(args) <= {"query", "sample", "evidence_id", *OPTIONS}
                    and args["evidence_id"] == raw["evidence_id"] == eid
                    and raw["retrieval_model_sha256"] == plan["deployed"]
                    and raw["search_query"] == args["query"] and raw["output_sha256"] == source["output_sha256"],
                    "Unexpected query or ranking configuration")
            flags = {k: args[k] for k in OPTIONS if k in args}
            queries.append({"step": step, "query": args["query"], **flags})
            expected.append({"step": step, "query_sha256": sha256(args["query"].encode()).hexdigest(),
                             "options": flags, "deployed": {
                                 "hits": raw["hit_count"], "anchors": [g["anchor_line"] for g in raw["search_groups"]],
                                 "ranges": ranges(r["line"] for r in raw["lines"]),
                                 "rows_sha256": sha256(canonical(raw["lines"])).hexdigest()}})
        fixed = [{"step": step, "ranges": ranges(r["line"] for r in raw["lines"])}
                 for step, raw in observations.items() if raw.get("evidence_id") == eid and step not in steps]
        plan["cases"][name] = {"sample_sha256": source["sample_sha256"], "evidence_id": eid,
                               "output_sha256": source["output_sha256"], "queries": queries}
        cases[name] = {"run": case["run"], "total_lines": source["total_lines"], "fixed": fixed,
                       "searches": expected}
    return plan, cases


def guest(plan):
    from scripts.sync_vm import DEST, SSH

    program = WORKER.read_bytes() + b"\nprint(json.dumps(measure(json.loads(" + repr(canonical(plan)).encode() + b"))))\n"
    command = ["ssh", *SSH, "-o", "ConnectTimeout=6", DEST,
               "sudo -n -u analyst env PYTHONPATH=/opt/stealer-lab:/opt/stealer-lab/deps /usr/bin/python3 -B -"]
    result = subprocess.run(command, input=program, stdout=subprocess.PIPE, check=True, timeout=240)
    require(len(result.stdout) <= 500_000, "Unexpected experiment size")
    return json.loads(result.stdout)


def merge_results(cases, result):
    """Accept candidate coordinates only after matching the original baseline line by line."""
    require(result.keys() == cases.keys(), "Different set of cases")
    for name, case in cases.items():
        for search, measured in zip(case["searches"], result[name], strict=True):
            require(all(measured[k] == search[k] for k in ("step", "query_sha256", "deployed")),
                    "Could not reproduce original query, anchors or rows")
            search["candidate"] = measured["candidate"]


def coordinates(spans, limit):
    require(all(type(a) is int and type(b) is int and 1 <= a <= b <= limit for a, b in spans),
            "Coordinates outside source")
    rows = expand(spans)
    require(ranges(rows) == spans, "Expected sorted non-overlapping ranges")
    return rows


def coverage(name, case, review):
    """Count a reference only after all of its lines have appeared, possibly across searches."""
    source = review["cases"][name]
    limit = case["total_lines"]
    require(case["run"] == source["run"] and type(limit) is int and 0 < limit <= 100_000, "Different run")
    pages = {r["step"]: coordinates(r["ranges"], limit) for r in case["fixed"]}
    require(len(pages) == len(case["fixed"]), "Repeated page")
    windows = {arm: pages.copy() for arm in ARMS}
    searches = case["searches"]
    require(len(searches) == {"aspnet": 11, "python": 12, "gomorrah": 15}[name], "Missing searches")
    for row in searches:
        step = row["step"]
        require(step not in windows["deployed"] and re.fullmatch("[0-9a-f]{64}", row["query_sha256"])
                and set(row["options"]) <= set(OPTIONS), "Duplicate or invalid search")
        require(row["deployed"]["hits"] == row["candidate"]["hits"], "Different number of literal matches")
        for arm in ARMS:
            value = row[arm]
            require(set(value) == {"hits", "anchors", "ranges", "rows_sha256"}
                    and re.fullmatch("[0-9a-f]{64}", value["rows_sha256"]), "Unexpected search output")
            rows = coordinates(value["ranges"], limit)
            anchors = value["anchors"]
            require(0 <= value["hits"] <= limit and len(anchors) == len(set(anchors)) <= min(2, value["hits"])
                    and set(anchors) <= rows and bool(rows) == bool(anchors) == bool(value["hits"]),
                    "Different or missing search anchor")
            windows[arm][step] = rows
        if row["candidate"]["ranges"] == row["deployed"]["ranges"]:
            require(row["deployed"]["rows_sha256"] == row["candidate"]["rows_sha256"], "Different source rows")

    result = {"searches": len(searches), "empty": sum(r["deployed"]["hits"] == 0 for r in searches),
              "changed_anchors": sum(r["deployed"]["anchors"] != r["candidate"]["anchors"] for r in searches),
              "changed_windows": sum(r["deployed"]["ranges"] != r["candidate"]["ranges"] for r in searches)}
    if not PROFILES[name]:
        return result

    required = {}
    for unit in read(PROFILES[name])["units"]:
        required[unit["id"]] = {n for ref in unit["source_references"]
                                for n in range(ref["line"], ref["end_line"] + 1)}
    require(all(rows and min(rows) >= 1 and max(rows) <= limit for rows in required.values()), "Invalid profile")
    first = {}
    for arm in ARMS:
        seen = set()
        first[arm] = {}
        for step, rows in sorted(windows[arm].items()):
            seen.update(rows)
            for key, needed in required.items():
                if needed <= seen:
                    first[arm].setdefault(key, step)
        result[arm] = {"found": len(first[arm]), "unique_rows": len(seen), "first_complete": first[arm]}

    old, new = first["deployed"], first["candidate"]
    matched = set(review["scores"][name]["final"]["matched"])
    require(required.keys() - old.keys() == set(source["gaps"]["missing_from_retrieval"]),
            "Baseline differs from the verified review")
    result.update(total=len(required), gained=sorted(new.keys() - old.keys()), lost=sorted(old.keys() - new.keys()),
                  lost_previously_reported=sorted(matched - new.keys()),
                  earlier=sorted(k for k in old.keys() & new.keys() if new[k] < old[k]),
                  later=sorted(k for k in old.keys() & new.keys() if new[k] > old[k]))
    return result


def receipt(cases, review, study):
    require(cases.keys() == PROFILES.keys(), "Cohort mismatch")
    summary = {name: coverage(name, case, review) for name, case in cases.items()}
    return {"scope": "Frozen search replay on development data. No agent run, new verdict or recall measurement.",
            "batch_sha256": digest(FIELD_BATCH), "review_sha256": digest(FIELD_REVIEW),
            "deployed_sha256": study["deployed_sha256"], "candidate_sha256": study["model_sha256"],
            "worker_sha256": digest(WORKER), "code": {n: digest(ROOT / "vm_tools" / n) for n in SELECTORS},
            "observations_sha256": sha256(canonical(cases)).hexdigest(), "cases": cases, "summary": summary}


def audit(*, private=False, replay=False, record=False):
    require(replay or not record, "Recording requires a VM replay")
    require(not record or not OUTPUT.exists(), "An experiment already exists")
    study = source_study()
    review = checked_review(private=private or replay, field=True)
    saved = None if record else read(OUTPUT)
    if replay or private:
        plan, cases = session_plan(review, study)
        if replay:
            merge_results(cases, guest(plan))
        else:
            merge_results(cases, {name: case["searches"] for name, case in saved["cases"].items()})
    else:
        cases = saved["cases"]
    result = receipt(cases, review, study)
    if record:
        dump_json(OUTPUT, result)
    else:
        require(result == saved, "VM study differs from the published observation or score")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-private", action="store_true", help="Check the baseline against the local logs")
    parser.add_argument("--replay-vm", action="store_true", help="Repeat both arms inside the running project VM")
    parser.add_argument("--record", action="store_true", help="Record the first VM measurement")
    args = parser.parse_args()
    study = audit(private=args.verify_private, replay=args.replay_vm, record=args.record)
    print(study["scope"])
    for name, row in study["summary"].items():
        print(name, row["searches"], "searches,", row["changed_windows"], "windows changed")
        if "total" in row:
            print("  Covered:", row["deployed"]["found"], "->", row["candidate"]["found"], "/", row["total"])
            print("  Gained:", len(row["gained"]), "Lost:", len(row["lost"]),
                  "Lost from previous report:", len(row["lost_previously_reported"]))
