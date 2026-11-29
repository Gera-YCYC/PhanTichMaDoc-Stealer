"""Replay URI decisions on sealed VM observations and export only bounded receipts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from lab_web.cases import directory, history, read, records_for, trusted_report
from lab_web.uri_review import checked_trial
from stealer_agent.journal import dump_json, verify_journal
from stealer_agent.uri_evidence import sites

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "deliverables/real-demo-evidence"
OUT = PUBLIC / "uri-review-study.json"
PROFILE = ROOT / "eval/reference_units/gomorrah.atomic-v1.json"
BASE = "20261128T030521_c76fc69a"
LATER = "20261128T102315_837894d1"
CONTROLS = ("20261128T031606_ca91de35", "20261128T164505_9cc9f2a2", "20261128T021511_bec5b2e5")
TRIALS = ("55b399044f66400f89db8046f6ec22cc", "c1f98017fffc44b793a48549d0362a86",
          "3cd8e42db78244898ce8a9d415def3ba")
# The analyst transcribed the path suffix from the original researcher's HTTP image.
# This is a coverage query for prior observations. It is never supplied to the agent.
EXTERNAL_QUERY = "/photos.php?hwid="
REFERENCE_URL = ("https://github.com/jstrosch/malware-samples/blob/"
                 "1b3add9538fc40c0e59bd7488d267b1ec796a43d/binaries/gomorrah/2020/April/README.md")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def hash_file(path):
    return sha256(path.read_bytes()).hexdigest()


def public_run(run):
    return read(PUBLIC / f"web-{run}.json")


def observations(run):
    path = directory(run) / "events.jsonl"
    verify_journal(path)
    digest = trusted_report(run)["sample_sha256"]
    counts = {"ilspy_rows":0, "ilspy_matches":0, "other_tool_matches":0}
    for line in path.read_bytes().splitlines():
        event = json.loads(line)
        if event["event"] != "observation":
            continue
        view = event["model_visible"]
        if view.get("status") != "ok":
            continue
        require(view["sample_sha256"] == digest, "Observation belongs to another sample")
        is_ilspy = view["tool"] == "decompile_dotnet"
        for row in view["lines"]:
            if is_ilspy:
                counts["ilspy_rows"] += 1
            if EXTERNAL_QUERY in row["text"].lower():
                counts["ilspy_matches" if is_ilspy else "other_tool_matches"] += 1
    return {"run":run, "journal_sha256":hash_file(path), **counts}


def case_summary(run):
    report = trusted_report(run)
    found = sites(records_for(run), report["sample_sha256"])
    accepted = report["analysis"]["claims"]
    requests = message_exposure(directory(run) / "events.jsonl", report)
    return {"run":run, "sample_sha256":report["sample_sha256"],
            "journal_sha256":hash_file(directory(run) / "events.jsonl"),
            "accepted_count":len(accepted), "verdict":report["analysis"]["verdict"], "sites":found,
            "message_exposure":requests,
            "previous_claims":{s["value"]:[c["id"] for c in accepted if c["kind"] == "ioc" and c["value"] == s["value"]]
                               for s in found}}


def message_exposure(path, parent):
    # Scan the actual messages presented to Qwen. Private journal fields outside messages
    # also contain the registry name and cannot be used to establish model exposure.
    stem = Path(parent["sample"]).stem.casefold()
    digest = parent["sample_sha256"].casefold()
    counts = {"requests":0, "registry_stem":0, "sample_sha256":0}
    for raw in path.read_bytes().splitlines():
        event = json.loads(raw)
        if event["event"] == "model_request":
            payload = json.dumps(event["messages"], ensure_ascii=False).casefold()
            counts["requests"] += 1
            counts["registry_stem"] += stem in payload
            counts["sample_sha256"] += digest in payload
    return counts


def collect(scope):
    parent = trusted_report(BASE)
    records = records_for(BASE)
    trials = []
    for trial_id in TRIALS:
        log = directory(BASE) / "uri-reviews" / trial_id / "events.jsonl"
        trial = checked_trial(log, BASE, records, parent)
        trial["message_exposure"] = message_exposure(log, parent)
        trial["kept"] = sum(bool(d["claim"]) for d in trial["decisions"])
        trials.append(trial)
    browser = read(ROOT / "evidence/local" / f"uri-web-{TRIALS[-1]}.json")
    return {"run":BASE, "model_digest":parent["model"]["digest"], "profile_sha256":hash_file(PROFILE),
            "cases":[case_summary(r) for r in (BASE, LATER, *CONTROLS)], "trials":trials,
            "researcher_readme":REFERENCE_URL, "external_observable":EXTERNAL_QUERY,
            "coverage":[observations(r) for r in scope], "browser":browser}


def verify(data):
    parent = public_run(BASE)
    require(data["run"] == BASE and data["model_digest"] == parent["model_digest"]
            and data["profile_sha256"] == hash_file(PROFILE), "Source identity changed")
    require(data["researcher_readme"] == REFERENCE_URL and data["external_observable"] == EXTERNAL_QUERY,
            "Different independent observation")
    require([c["run"] for c in data["cases"]] == [BASE, LATER, *CONTROLS], "Different comparison cases")
    for case in data["cases"]:
        baseline = public_run(case["run"])
        require((case["sample_sha256"], case["journal_sha256"], case["accepted_count"], case["verdict"]) ==
                (baseline["sha256"], baseline["journal_sha256"], baseline["accepted_claims"], baseline["verdict"]),
                "Changed parent report")
    base = data["cases"][0]
    bound = base["sites"]
    output = read(PROFILE)["source_references"][0]
    require(all(s["output_sha256"] == output["output_sha256"] for s in bound), "Different ILSpy listing")
    refs = [u["source_references"] for u in read(PROFILE)["units"] if u["id"] in ("logs-fragment", "screen-fragment")]
    require(all(all(r["evidence_id"] == output["evidence_id"] for r in pair) for pair in refs),
            "Reference cites a different ILSpy output")
    exact = sum(any((s["literal_line"], s["argument_line"]) == (pair[0]["line"], pair[1]["line"])
                    for s in bound) for pair in refs)
    require([t["id"] for t in data["trials"]] == list(TRIALS), "Incomplete model trials")
    for trial in data["trials"]:
        decisions = trial["decisions"]
        require(len(decisions) == trial["model_calls"] == 2 and trial["kept"] == sum(bool(d["claim"]) for d in decisions)
                and all(d["site"] in bound for d in decisions) and re.fullmatch("[0-9a-f]{64}", trial["journal_tip"]),
                "Inconsistent model receipt")
        require(trial["message_exposure"] == {"requests":len(decisions), "registry_stem":0, "sample_sha256":0},
                "Identity present in supplemental requests")
    coverage = data["coverage"]
    ids = {r["run"] for r in coverage}
    require(len(ids) == len(coverage) and {BASE,LATER} <= ids and all(r["ilspy_rows"] > 0 for r in coverage),
            "Invalid observation scope")
    for r in coverage:
        receipt = PUBLIC / ("web-" + r["run"] + ".json")
        if receipt.is_file():
            require(r["journal_sha256"] == read(receipt)["journal_sha256"], "Changed source journal")
    latest = data["trials"][-1]
    expected = [n for d in latest["decisions"] for n in (d["site"]["literal_line"],d["site"]["argument_line"])]
    browser = data["browser"]
    require(browser == {"run":BASE, "trial":latest["id"], "journal_tip":latest["journal_tip"], "model_calls":2,
                        "operation":"reopen_saved_review", "widths":[{"width":w,"opened":expected} for w in (1360,390)],
                        "errors":[]}, "Browser did not reopen the recorded source lines")
    return {"sites":len(bound), "values":len({s["value"] for s in bound}), "exact_reference_pairs":exact,
            "reference_pairs":len(refs), "calls":sum(t["model_calls"] for t in data["trials"]),
            "kept":sum(t["kept"] for t in data["trials"]), "journals":len(coverage),
            "ilspy_hits":sum(r["ilspy_matches"] > 0 for r in coverage),
            "other_tool_hits":sum(r["other_tool_matches"] > 0 for r in coverage)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--collect", action="store_true")
    mode.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    if args.collect:
        scope = sorted(r["run"] for r in history() if r["sample"] == "public_gomorrah.bin" and r["run"] <= LATER)
        data = collect(scope)
        verify(data)
        dump_json(OUT, data)
    data = read(OUT)
    if args.verify_private:
        require(data == collect([r["run"] for r in data["coverage"]]), "Local replay differs from published receipt")
    print(json.dumps(verify(data)))


if __name__ == "__main__":
    main()
