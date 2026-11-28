"""Pair real VM searches at the same query budget. Publish only positions and measurements."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from time import perf_counter
from uuid import uuid4

from eval.transfer_live_audit import check
from eval.web_report_exposure import events, reconstruct, request_windows, required_rows, source_id
from eval.web_report_quality import EVIDENCE, PROFILE, ROOT, dotnet_profiles, read
from stealer_agent.journal import Journal, dump_json, utc_now, verify_journal
from stealer_agent.transport import ToolClient

PLAN = ROOT / "eval/adjudications/search-diversity-protocol.json"
PUBLIC = EVIDENCE / "search-diversity.json"
MODES = ("ranked", "fresh")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ranges(numbers):
    spans = []
    for n in sorted(set(numbers)):
        if spans and n == spans[-1][1] + 1:
            spans[-1][1] = n
        else:
            spans.append([n, n])
    return spans


def expand(spans):
    return {n for first, last in spans for n in range(first, last + 1)}


def profile_path(branch):
    return PROFILE if branch == "python" else dotnet_profiles()[branch][1]


def original(branch, run):
    profile = read(profile_path(branch))
    journal = events(run)
    eid = source_id(profile, journal)
    record = reconstruct(journal)[eid]
    historical = None
    expected_rows = {}
    if branch == "python":
        historical = {}
        raw_by_eid = {}
        for rid in ("20261127T211223_9602dfdd", "20261127T230331_8bd30a1f"):
            origin = events(rid)
            historical.update(reconstruct(origin))
            for event in origin:
                if event["event"] == "observation":
                    obs = event["raw"]
                    raw_by_eid.setdefault(obs["evidence_id"], {}).update({r["line"]:r for r in obs["lines"]})
        for unit in profile["units"]:
            for ref in unit["source_references"]:
                for n in range(ref["line"], ref["end_line"] + 1):
                    row = raw_by_eid[ref["evidence_id"]][n]
                    require(expected_rows.setdefault(n,row) == row, "Conflicting historical source rows")
    windows = request_windows(journal, eid, record["line_map"], include_flow=True)
    grade = read(EVIDENCE / f"transfer-live-{run}.json")
    verified = check(run, grade["interaction"], include_coverage=True)
    kept = set(verified.pop("covered_units"))
    require(verified == grade, "Historical claim grades differ")
    units = []
    for unit in profile["units"]:
        needed = required_rows(unit, record, profile, historical)
        state = ("retained" if unit["id"] in kept else
                 "one_prompt" if any(needed <= w for w in windows) else
                 "retrieved" if needed <= record["line_map"].keys() else "missing_rows")
        units.append({"id":unit["id"], "required":ranges(needed), "state":state})
    actions = {e["step"]:e for e in journal if e["event"] == "action_dispatched"}
    observations = {e["step"]:e["raw"] for e in journal if e["event"] == "observation"}
    return record, grade, units, actions, observations, expected_rows


def fresh_source(vm, sample, branch, actions, observations):
    # Recreate the local extraction in the current VM session. An evidence ID
    # from a previous VM session cannot identify a file in this one.
    ids = {}
    steps = [1,2,4,5] if branch == "python" else [1,2]
    for step in steps:
        event, old = actions[step], observations[step]
        args = dict(event["arguments"], sample=sample)
        if "evidence_id" in args:
            args["evidence_id"] = ids[args["evidence_id"]]
        new = vm.call(event["action"], args)
        require(new["status"] == "ok" and new["sample_sha256"] == old["sample_sha256"]
                and new["tool"] == old["tool"], "Fresh VM extraction differs")
        ids[old["evidence_id"]] = new["evidence_id"]
    return new


def run_pair(vm, branch, run, index, log):
    record, grade, units, actions, observations, expected_rows = original(branch, run)
    live = read(EVIDENCE / f"web-{run}.json")
    sample = live["sample"]
    fresh = fresh_source(vm, sample, branch, actions, observations)
    profile = read(profile_path(branch))
    expected_source = next((r["parser_source_sha256"] for r in profile["source_references"]
                            if isinstance(r, dict) and "parser_source_sha256" in r), record["output_sha256"])
    require(fresh["tool"] == record["tool"] and fresh["sample_sha256"] == profile["sample_sha256"],
            "Fresh source has a different sample or parser")
    if branch != "python":
        require(fresh["output_sha256"] == expected_source, "Different ILSpy output")
    def observed_rows(obs):
        for row in obs["lines"]:
            if row["line"] in expected_rows:
                require(row == expected_rows[row["line"]], "Changed Python reference coordinates or source text")
        return ranges(r["line"] for r in obs["lines"])
    case = {"run":run, "sample_sha256":fresh["sample_sha256"], "source_sha256":expected_source,
            "fresh_output_sha256":fresh["output_sha256"], "parent_journal_sha256":grade["journal_sha256"],
            "profile_sha256":grade["source_profile_sha256"], "units":units,
            "initial_rows":observed_rows(fresh), "steps":[]}
    log.append("case_opened", branch=branch, case={k:v for k,v in case.items() if k != "steps"})
    anchors = {mode:[] for mode in MODES}
    for step, event in actions.items():
        if event["action"] != "search_evidence":
            continue
        args = dict(event["arguments"])
        require(args["evidence_id"] == record["evidence_id"], "Search used another parser source")
        args.update(sample=sample, evidence_id=fresh["evidence_id"])
        old = observations[step]
        row = {"step":step, "query_sha256":sha256(args["query"].encode()).hexdigest()}
        for mode in MODES[::(-1 if (index + step) % 2 else 1)]:
            request = dict(args)
            if mode == "fresh" and anchors[mode] and not any(k.startswith("verify_") for k in args):
                request["previous_anchors"] = anchors[mode][-64:]
            log.append("query", branch=branch, step=step, mode=mode, query_sha256=row["query_sha256"],
                       history=request.get("previous_anchors", []))
            started = perf_counter()
            obs = vm.call("search_evidence", request)
            seconds = round(perf_counter()-started, 4)
            require(obs["status"] == "ok" and obs["evidence_id"] == fresh["evidence_id"]
                    and obs["output_sha256"] == fresh["output_sha256"] and obs["search_query"] == args["query"]
                    and obs["hit_count"] == old["hit_count"]
                    and obs["retrieval_model_sha256"] == old["retrieval_model_sha256"]
                    == sha256((ROOT / "vm_tools/code_ranker.json").read_bytes()).hexdigest(),
                    "Different query, search inputs or ranker weights")
            if obs.get("search_groups"):
                require(obs.get("syntax_context", {}).get("source_sha256") ==
                        (expected_source if branch == "python" else old["syntax_context"]["source_sha256"]),
                        "Different parser coordinate system")
            groups = obs["search_groups"]
            opened = [g["anchor_line"] for g in groups]
            if mode == "ranked":
                require(opened == [g["anchor_line"] for g in old["search_groups"]], "Ranked control differs from original anchors")
            swapped = [g["replaces_anchor"] for g in groups if "replaces_anchor" in g]
            require(all(n in anchors[mode] for n in swapped), "Replacement was not read before")
            anchors[mode].extend(n for n in opened if n not in anchors[mode])
            row[mode] = {"hits":obs["hit_count"], "anchors":opened, "replaced":swapped, "seconds":seconds,
                         "rows":observed_rows(obs)}
            log.append("result", branch=branch, step=step, mode=mode, result=row[mode])
        case["steps"].append(row)
    return case


def measure(study):
    plan = read(PLAN)
    require(study["protocol_sha256"] == sha256(PLAN.read_bytes()).hexdigest()
            and set(study["cases"]) == set(plan["runs"]), "Incomplete or changed protocol")
    output = {}
    for branch, run in plan["runs"].items():
        case = study["cases"][branch]
        profile = read(profile_path(branch))
        live = read(EVIDENCE / f"web-{run}.json")
        grade = read(EVIDENCE / f"transfer-live-{run}.json")
        require(case["run"] == run and case["sample_sha256"] == live["sha256"] == profile["sample_sha256"]
                and case["parent_journal_sha256"] == live["journal_sha256"] == grade["journal_sha256"]
                and case["profile_sha256"] == sha256(profile_path(branch).read_bytes()).hexdigest(),
                "Case does not match the archived grade and source")
        units = {u["id"]:u for u in case["units"]}
        require(len(units) == len(case["units"]) == len(profile["units"])
                and len([u for u in units.values() if u["state"] == "retained"]) == grade["graded_score"]["correct"],
                "Missing reference units or mismatch with report recall")
        for u in profile["units"]:
            refs = [(r["line"],r["end_line"]) for r in u["source_references"]]
            require(expand(units[u["id"]]["required"]) == expand(refs), "Changed reference rows")
        initial = expand(case["initial_rows"])
        seen = {mode:set(initial) for mode in MODES}
        prior = {mode:set() for mode in MODES}
        swaps = 0
        seconds = {mode:0 for mode in MODES}
        expected = [e["step"] for e in live["gaps"] if "hit_count" in e]
        # A search without an open hypothesis still counts against the budget.
        actual = [s["step"] for s in case["steps"]]
        require(actual == sorted(set(actual)) and set(expected) <= set(actual) and
                len(case["steps"]) == live["metrics"]["tool_calls"] - (5 if branch == "python" else 2),
                "Paired search budget differs from the original")
        for s in case["steps"]:
            a,b = s["ranked"],s["fresh"]
            require(a["hits"] == b["hits"] and a["anchors"][:1] == b["anchors"][:1] and
                    len(a["anchors"]) == len(b["anchors"]) <= 2, "Different query or primary hit")
            if b["replaced"]:
                require(len(b["anchors"]) == 2 and b["replaced"] == a["anchors"][1:]
                        and a["anchors"][1] in prior["fresh"] and b["anchors"][1] not in prior["fresh"],
                        "Expected one previously opened secondary hit")
                swaps += 1
            else:
                require(a["anchors"] == b["anchors"], "Unexplained change in anchors")
            for mode in MODES:
                rows = expand(s[mode]["rows"])
                require(set(s[mode]["anchors"]) <= rows, "Anchor missing from returned rows")
                seen[mode].update(rows)
                prior[mode].update(s[mode]["anchors"])
                seconds[mode] += s[mode]["seconds"]
        covered = {mode:{uid for uid,u in units.items() if expand(u["required"]) <= seen[mode]} for mode in MODES}
        gained = covered["fresh"] - covered["ranked"]
        output[branch] = {"omissions":dict(Counter(u["state"] for u in units.values() if u["state"] != "retained")),
                          "searches":len(case["steps"]), "swapped":swaps,
                          "rows":{m:len(seen[m]) for m in MODES}, "complete":{m:len(covered[m]) for m in MODES},
                          "gained":sorted(gained), "gained_previously_missed":sorted(k for k in gained if units[k]["state"] != "retained"),
                          "lost":sorted(covered["ranked"]-covered["fresh"]), "seconds":{m:round(seconds[m],3) for m in MODES}}
    return output


def live_study():
    cfg = read(ROOT / "config/host.web.example.json")
    vm = ToolClient(cfg, (ROOT / "config/lab.token").read_text().strip())
    health = vm.inspect()
    log = Journal(ROOT / "private/search-diversity" / ("pair_" + uuid4().hex[:12]))
    study = {"started":utc_now(), "trial":log.directory.name,
             "ranker_sha256":sha256((ROOT / "vm_tools/code_ranker.json").read_bytes()).hexdigest(),
             "protocol_sha256":sha256(PLAN.read_bytes()).hexdigest(), "cases":{}}
    log.append("started", trial=study["trial"], protocol_sha256=study["protocol_sha256"],
               isolation=health["isolation"]["checks"])
    try:
        for i,(branch,run) in enumerate(read(PLAN)["runs"].items()):
            study["cases"][branch] = run_pair(vm, branch, run, i, log)
            print(branch, len(study["cases"][branch]["steps"]), flush=True)
    except Exception as exc:
        log.append("failed", error=type(exc).__name__)
        raise
    study["finished"] = utc_now()
    study["results"] = measure(study)
    log.append("finished", results=study["results"])
    verify_journal(log.path)
    study["journal_sha256"] = sha256(log.path.read_bytes()).hexdigest()
    out = log.directory / "study.json"
    dump_json(out, study)
    print(out, flush=True)
    return study


def verify_private(study):
    path = ROOT / "private/search-diversity" / study["trial"] / "events.jsonl"
    verify_journal(path)
    log = list(map(json.loads, path.read_bytes().splitlines()))
    require(sha256(path.read_bytes()).hexdigest() == study["journal_sha256"]
            and log[0]["protocol_sha256"] == study["protocol_sha256"] and log[-1]["results"] == measure(study),
            "Trial journal differs from the portable receipt")
    for branch, case in study["cases"].items():
        entries = [e for e in log if e.get("branch") == branch]
        require(entries.pop(0)["case"] == {k:v for k,v in case.items() if k != "steps"}
                and len(entries) == len(case["steps"]) * 4, "Incomplete paired search log")
        for i, step in enumerate(case["steps"]):
            observed_modes = set()
            for start in (i*4, i*4+2):
                request, response = entries[start:start+2]
                mode = request["mode"]
                require(request["event"] == "query" and response["event"] == "result"
                        and request["step"] == response["step"] == step["step"]
                        and request["query_sha256"] == step["query_sha256"] and response["mode"] == mode
                        and response["result"] == step[mode], "Paired request or result differs")
                observed_modes.add(mode)
            require(observed_modes == set(MODES), "Duplicate arm")
        source_units = original(branch, case["run"])[2]
        require(source_units == case["units"], "Omissions differ from the original model and VM journals")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    study = live_study() if args.live else read(PUBLIC)
    result = measure(study)
    require(result == study["results"], "Published scores differ")
    if args.live or args.verify_private:
        verify_private(study)
    print(result)
