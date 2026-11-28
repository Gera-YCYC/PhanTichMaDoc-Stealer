"""Compare two SLM reviews on immutable .NET reader excerpts, with matched references."""
import argparse
from hashlib import sha256
import json
import subprocess
from uuid import uuid4

from eval.search_diversity import require
from eval.web_report_exposure import events, reconstruct
from eval.web_report_quality import EVIDENCE, ROOT, read
from stealer_agent.journal import Journal, canonical, dump_json, record_model_request, verify_journal
from stealer_agent.operation_assertions import catalog, render
from stealer_agent.operation_context import valid_operations
from stealer_agent.operation_review import review_entries
from stealer_agent.transport import OllamaClient

PLAN = ROOT / "eval/adjudications/reader-origin-protocol.json"
OUT = EVIDENCE / "reader-origin-review.json"
MODES = ("plain", "context")
RECHECK = ROOT / "evidence/local/reader-origin-recheck.json"
PARSER_FILES = ("vm_tools/table_access.py", "vm_tools/reader_origin_check.py", "vm_tools/operation_dotnet.py",
                "stealer_agent/reader_origin.py", "stealer_agent/operation_assertions.py",
                "stealer_agent/operation_review.py")


def digest(value):
    return sha256(canonical(value)).hexdigest()


def source_entries(run):
    source = read(EVIDENCE / f"web-{run}.json")
    records = reconstruct(events(run))
    require(sha256((ROOT / "runs" / run / "events.jsonl").read_bytes()).hexdigest() == source["journal_sha256"],
            "Parent journal changed")
    entries, _ = catalog(records, source["sha256"])
    entries = [e for e in entries if e["operation"] in {"reader_named_field", "reader_ordinal_field"}]
    facts = {f["fact_id"]:f for record in records.values() for f in valid_operations(record)}
    return entries, facts, source


def guest_origins(excerpts):
    from scripts.sync_vm import DEST, SSH
    command = "cd /opt/stealer-lab && PYTHONPATH=/opt/stealer-lab:/opt/stealer-lab/deps python3 -m vm_tools.reader_origin_check"
    output = subprocess.check_output(["ssh", *SSH, DEST, command], input=canonical(excerpts), timeout=30)
    origins = json.loads(output)
    require(isinstance(origins, list) and len(origins) == len(excerpts), "Incomplete guest result")
    return origins


def live():
    cfg = read(ROOT / "config/host.web.example.json")
    model = OllamaClient(cfg)
    info = model.inspect()
    plan = read(PLAN)
    journal = Journal(ROOT / "private/reader-origin" / ("pair_" + uuid4().hex[:12]))
    study = {"trial":journal.directory.name, "protocol_sha256":sha256(PLAN.read_bytes()).hexdigest(),
             "model_digest":info["digest"], "samples":{}}
    journal.append("started", config={k:cfg[k] for k in ("model","seed","num_ctx","num_predict","think")}, **study)
    for branch, run in [("gomorrah", plan["baseline_run"]), ("mercurial", plan["negative_run"])]:
        entries, facts, source = source_entries(run)
        require(info["digest"] == source["model_digest"], "Different model from original report")
        excerpts = [e["evidence"][0]["quote"] for e in entries]
        origins = guest_origins(excerpts)
        journal.append("guest_review", sample=branch, input_sha256=digest(excerpts), origins=origins)
        sample = {"run":run, "journal_sha256":source["journal_sha256"], "arms":{}, "sites":[]}
        for e, origin in zip(entries, origins):
            refs = e["evidence"]
            fact = facts[e["fact_id"]]
            require(len(refs) == 3 and e["text"] == render(fact) and "reader_origin" not in fact,
                    "Expected the original three-span, unlabelled reader assertion")
            sample["sites"].append({"fact":e["fact_id"], "lines":[r["line"] for r in refs],
                                    "refs_sha256":digest(refs), "origin":origin})
        for mode in MODES if branch == "gomorrah" else reversed(MODES):
            payload = []
            for e, origin in zip(entries, origins):
                if mode == "context" and origin:
                    e = {**e, "text":render({**facts[e["fact_id"]], "reader_origin":origin})}
                payload.append(e)
            usage = {"calls":0, "prompt_tokens":0, "completion_tokens":0, "seconds":0.0}
            def invoke(messages, schema, phase, exposure):
                record_model_request(journal, step=journal.sequence + 1, messages=messages,
                                     schema=schema, phase=phase, evidence=exposure, branch=branch, arm=mode)
                answer, stats = model.chat(messages, schema)
                journal.append("model_response", response=answer, branch=branch, arm=mode, metrics=stats)
                usage["calls"] += 1
                for key in ("prompt_tokens","completion_tokens"):
                    usage[key] += stats[key]
                usage["seconds"] += stats["latency_s"]
                return answer
            chosen = review_entries(payload, invoke, journal, [], [])
            sample["arms"][mode] = {"selected":list(chosen), "usage":usage}
        study["samples"][branch] = sample
    journal.append("finished", study=study)
    verify_journal(journal.path)
    study["journal_sha256"] = sha256(journal.path.read_bytes()).hexdigest()
    summarize(study)
    dump_json(journal.directory / "study.json", study)
    print(journal.directory)
    return study


def summarize(study):
    plan = read(PLAN)
    require(study["protocol_sha256"] == sha256(PLAN.read_bytes()).hexdigest()
            and set(study["samples"]) == set(plan["field_sites"]), "Protocol or cases changed")
    summary = {}
    for branch, sample in study["samples"].items():
        expected = plan["baseline_run"] if branch == "gomorrah" else plan["negative_run"]
        parent = read(EVIDENCE / f"web-{expected}.json")
        sites = sample["sites"]
        require(sample["run"] == expected and sample["journal_sha256"] == parent["journal_sha256"]
                and study["model_digest"] == parent["model_digest"], "Trial parent differs")
        require(sorted(s["lines"][-1] for s in sites) == plan["field_sites"][branch]
                and len({s["fact"] for s in sites}) == len(sites), "Unexpected field sites")
        scores = {}
        for mode in MODES:
            arm = sample["arms"][mode]
            kept = set(arm["selected"])
            require(len(kept) == len(arm["selected"]) and kept <= {s["fact"] for s in sites}, "Unknown model selection")
            counts = dict(TP=0, FP=0, TN=0, FN=0)
            for site in sites:
                ctor = site["lines"][0]
                label = plan["known_constructor_rows"].get(str(ctor)) if branch == "gomorrah" else None
                require(label or ctor in plan["unresolved_constructor_rows"][branch], "Unregistered constructor")
                got = site["origin"] if mode == "context" and site["fact"] in kept else None
                if got and got != {"product":label, "store":plan["expected_store"]}:
                    counts["FP"] += 1
                    counts["FN"] += int(bool(label))
                else:
                    counts[("TP" if got else "FN") if label else "TN"] += 1
            scores[mode] = {**counts, "selected":len(kept), **arm["usage"]}
        summary[branch] = scores
    return summary


def verify_private(study):
    path = ROOT / "private/reader-origin" / study["trial"] / "events.jsonl"
    verify_journal(path)
    log = list(map(json.loads, path.read_bytes().splitlines()))
    require(sha256(path.read_bytes()).hexdigest() == study["journal_sha256"] and log[-1]["event"] == "finished"
            and log[-1]["study"] == {k:v for k,v in study.items() if k != "journal_sha256"}, "Changed trial")
    require(log[0]["event"] == "started" and log[0]["model_digest"] == study["model_digest"]
            and log[0]["protocol_sha256"] == study["protocol_sha256"], "Trial identity differs")
    for branch, sample in study["samples"].items():
        entries, facts, _ = source_entries(sample["run"])
        guest, = (e for e in log if e["event"] == "guest_review" and e["sample"] == branch)
        require(guest["input_sha256"] == digest([e["evidence"][0]["quote"] for e in entries])
                and guest["origins"] == [s["origin"] for s in sample["sites"]], "VM inputs or output differ")
        batches = {}
        for mode in MODES:
            requests = [e for e in log if e["event"] == "model_request" and e["branch"] == branch and e["arm"] == mode]
            reviewed, kept = [], []
            batches[mode] = []
            observed = {"calls":0, "prompt_tokens":0, "completion_tokens":0, "seconds":0.0}
            for request in requests:
                response = log[request["sequence"]]
                require(response["event"] == "model_response" and response["arm"] == mode
                        and response["branch"] == branch, "Unpaired response")
                payload = json.loads(request["messages"][-1]["content"])
                batches[mode].append(len(payload))
                observed["calls"] += 1
                for key in ("prompt_tokens", "completion_tokens"):
                    observed[key] += response["metrics"][key]
                observed["seconds"] += response["metrics"]["latency_s"]
                require(set(response["response"]) == set(payload) and all(type(v) is bool for v in response["response"].values()),
                        "Model choices differ from the review schema")
                for key, item in payload.items():
                    i = len(reviewed)
                    site, entry = sample["sites"][i], entries[i]
                    fact = facts[entry["fact_id"]]
                    origin = site["origin"] if mode == "context" else None
                    expected = render({**fact, "reader_origin":origin} if origin else fact)
                    require(site["fact"] == entry["fact_id"] and site["refs_sha256"] == digest(entry["evidence"])
                            and site["lines"] == [r["line"] for r in entry["evidence"]]
                            and item == {"assertion":expected, "references":entry["evidence"]}, "Review evidence differs")
                    reviewed.append(site["fact"])
                    if response["response"][key]:
                        kept.append(site["fact"])
            require(len(reviewed) == len(entries) and kept == sample["arms"][mode]["selected"]
                    and observed == sample["arms"][mode]["usage"], "Incomplete review or telemetry")
        require(batches["plain"] == batches["context"], "Different batch boundaries")


def recheck_vm(study):
    from stealer_agent.journal import utc_now
    preflight = read(ROOT / "evidence/local/lab-verification.json")
    hashes = {name:sha256((ROOT / name).read_bytes()).hexdigest() for name in PARSER_FILES}
    require(preflight["source_matches_vm"] and not preflight["vm"]["default_routes"]
            and all(h == preflight["vm"]["source"][n] == preflight["host_source"][n] for n,h in hashes.items()),
            "Start the lab to sync and verify the parser first")
    checked = {}
    for branch, sample in study["samples"].items():
        entries, _, _ = source_entries(sample["run"])
        excerpts = [e["evidence"][0]["quote"] for e in entries]
        labels = guest_origins(excerpts)
        require(labels == [s["origin"] for s in sample["sites"]], "Guest labels differ from the measured trial")
        checked[branch] = {"run":sample["run"], "excerpts":len(excerpts), "input_sha256":digest(excerpts),
                           "labels_sha256":digest(labels), "with_origin":sum(x is not None for x in labels)}
    dump_json(RECHECK, {"scope":"Archived constructor arguments only", "checked_at":utc_now(),
                        "vm_verified_at":preflight["created_at"], "guest_source_files":len(preflight["vm"]["source"]),
                        "default_routes":0, "parser_files":hashes, "study_sha256":study["journal_sha256"],
                        "samples":checked, "new_model_calls":0})
    print("VM constructor checks:", {k:v["excerpts"] for k,v in checked.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--recheck-vm", action="store_true", help="Run the current VM parser on the archived trial inputs")
    parser.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    result = live() if args.live else read(OUT)
    if args.live or args.verify_private or args.recheck_vm:
        verify_private(result)
    if args.recheck_vm:
        recheck_vm(result)
    print(summarize(result))
