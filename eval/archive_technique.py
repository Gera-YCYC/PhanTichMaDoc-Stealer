"""Trace PY24-A29 from sealed web requests to a separate Qwen technique review."""
import argparse
from hashlib import sha256
import json
import re

from eval.archive_operations import links
from eval.vm_input_runs import require
from eval.web_report_exposure import python_origins, request_windows, required_rows, source_id
from eval.web_report_quality import EVIDENCE, PROFILE, ROOT, read
from eval.web_v5_review import BATCH, FIELD_BATCH, FIELD_REVIEW, REVIEW, WRITER_BATCH, WRITER_REVIEW, digest
from scripts.replay_card_report import reconstruct, select_reporter
from stealer_agent.grounding import validate_report
from stealer_agent.journal import canonical, dump_json, record_model_request, verified_entries
from stealer_agent.technique_review import archive_references

COHORTS = ((BATCH, REVIEW), (WRITER_BATCH, WRITER_REVIEW), (FIELD_BATCH, FIELD_REVIEW))
PUBLIC = EVIDENCE / "archive-technique-20261220.json"
CONFIG = ROOT / "config/host.web.example.json"
TRIAL = "20261220T160958_bd62003a"
STAGE_SHA = "d5a9c1654215f316cc3d8ba581fb808c6721a6805710b8fec5976250854c52b7"
UNIT = "PY24-A29"
TECHNIQUE = "T1560.002"


def sealed(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, "Journal differs from the measured run")
    return list(verified_entries(raw.splitlines()))


def replay_stage(row, source, evidence):
    """Regenerate requests with the measured reporter, accepting exact recorded exchanges only."""
    folder = ROOT / "private/report-experiments" / TRIAL
    log = sealed(folder / "events.jsonl", STAGE_SHA)
    first, settings, *trace, final = log
    reporter, files, path = select_reporter("techniques")
    require(first["event"] == "replay_started" and settings["event"] == "replay_settings"
            and settings["method"] == "techniques" and final["event"] == "technique_stage_finished"
            and first["source_run"] == row["run"] and first["source_journal_sha256"] == row["journal_sha256"]
            and first["model"]["digest"] == row["model"], "Different technique stage or input")
    require(first["source_files"] == files and first["source_manifest_sha256"] == sha256(canonical(files)).hexdigest()
            and first["reporter_implementation_path"] == path and first["reporter_source_sha256"] == files[path],
            "Reporter differs from measured revision")
    cfg = read(CONFIG)
    require(first["config_file_sha256"] == digest(CONFIG)
            and first["config"] == {k: v for k, v in cfg.items() if "token" not in k}
            and all(cfg[k] == source[0]["config"][k] for k in ("model", "seed", "num_ctx", "think", "num_predict")),
            "Different model settings")
    stream = iter(trace)
    usage = []

    class Audit:
        def append(self, event, **fields):
            saved = next(stream, None)
            require(saved and saved["event"] == event and all(
                canonical(saved[k]) == canonical(v) for k, v in fields.items()), f"Different {event}")

    audit = Audit()

    def recorded(messages, schema, phase, exposure):
        step = len(usage) + 1
        record_model_request(audit, step=step, messages=messages, schema=schema, phase=phase, evidence=exposure)
        reply = next(stream, None)
        require(reply and reply["event"] == "model_response" and reply["step"] == step
                and reply["phase"] == phase == "technique_review", "Unpaired model request")
        stats = reply["metrics"]
        require(stats["done"] is True and stats["done_reason"] == "stop" and stats["served_model"] == cfg["model"]
                and json.loads(stats["raw_response"]) == reply["response"], "Different Ollama response")
        usage.append(stats)
        return reply["response"]

    claims, accepted = [], []
    reporter(evidence, row["sha256"], recorded, audit, claims, accepted)
    require(next(stream, None) is None and accepted == claims == final["selected"], "Different decisions")
    checked = validate_report({"claims": accepted, "verdict": "inconclusive", "verdict_claim_ids": [],
                               "limitations": ["Static technique review only."]}, evidence, row["sha256"])
    require(checked["claims"] == accepted and not checked["rejected_claims"], "Invalid technique citation")
    metrics = final["metrics"]
    require(len(usage) == metrics["model_calls"] and all(
        sum(u[key] for u in usage) == metrics[key] for key in ("prompt_tokens", "completion_tokens")),
        "Token or request count mismatch")
    selected = [{"technique_id": c["technique_id"], "source": [
        {k: ref[k] for k in ("evidence_id", "line", "end_line")} for ref in c["evidence"]
    ]} for c in accepted]
    receipt = read(folder / "technique-receipt.json")
    require(receipt == {
        "kind": "real-model-technique-stage-on-captured-vm-features", "run_id": TRIAL,
        "source_run": row["run"], "sample_sha256": row["sha256"], "model_digest": row["model"],
        "metrics": metrics, "source_journal_sha256": row["journal_sha256"], "stage_journal_sha256": STAGE_SHA,
        "code_sha256": files[path], "selected": selected, "full_agent_run": False,
    }, "Different stage receipt")
    return {**receipt, "config_sha256": first["config_file_sha256"], "manifest_sha256": first["source_manifest_sha256"]}


def reference():
    profile = read(PROFILE)
    unit, = [u for u in profile["units"] if u["id"] == UNIT]
    require(unit["kind"] == "attack" and unit["proposition"].startswith(TECHNIQUE + ":"), "Different A29")
    return profile, unit


def collect():
    profile, unit = reference()
    history = python_origins()
    records = []
    for batch, _ in COHORTS:
        for row in read(batch)["attempts"]:
            folder = ROOT / "runs" / row["run"]
            log = sealed(folder / "events.jsonl", row["journal_sha256"])
            report = read(folder / "report.private.json")
            require(log[-1]["event"] == "run_finished" and log[-1]["result"] == report
                    and log[-1]["sha256"] == row["journal_tip"] and report["run_id"] == row["run"]
                    and report["sample_sha256"] == row["sha256"] and report["model"]["digest"] == row["model"],
                    "Different web report")
            evidence = reconstruct(log)
            candidates = {eid: refs for eid, record in evidence.items()
                          if record["status"] == "ok" and record["tool"] in {
                              "decode_python_literals", "decompile_python", "decompile_dotnet"}
                          and (refs := archive_references(record, row["sha256"]))}
            item = {"run": row["run"], "journal_sha256": row["journal_sha256"], "candidates": len(candidates)}
            records.append(item)
            if row["sha256"] != profile["sample_sha256"]:
                continue
            eid = source_id(profile, log)
            require(set(candidates) == {eid}, "Archive candidate must match the reference source")
            src = evidence[eid]
            wanted = required_rows(unit, src, profile, history)
            windows = request_windows(log, eid, src["line_map"], include_flow=True)
            require(wanted <= set().union(*windows), "Source rows absent across original requests")
            item.update(eid=eid, original=[len(w & wanted) for w in windows],
                        grouped=[[r["line"], r["end_line"]] for r in candidates[eid]])
            if batch == FIELD_BATCH:
                stage = replay_stage(row, log, evidence)
                graph = links(evidence, row["sha256"])
    return {"profile_sha256": digest(PROFILE), "runs": records, "stage": stage, "graph": graph}


def dashboard(data):
    """Cross-check public coordinates. Only the lab can reproduce the private messages."""
    profile, unit = reference()
    required = [[s["line"], s["end_line"]] for s in unit["source_references"]]
    wanted = {n for a, b in required for n in range(a, b + 1)}
    stage = data["stage"]
    require(stage["full_agent_run"] is False and stage["run_id"] == TRIAL and stage["stage_journal_sha256"] == STAGE_SHA
            and stage["config_sha256"] == digest(CONFIG) and stage["sample_sha256"] == profile["sample_sha256"]
            and data["profile_sha256"] == digest(PROFILE), "Unbound technique review")
    records = {r["run"]: r for r in data["runs"]}
    require(len(records) == len(data["runs"]) == 3 * len(COHORTS), "Missing or duplicate run")
    rows = []
    for batch, review in COHORTS:
        original = read(review)["cases"]["python"]
        require(original["profile_sha256"] == data["profile_sha256"]
                and UNIT in original["gaps"]["split_across_requests"], "Different historical grade")
        for row in read(batch)["attempts"]:
            item = records.pop(row["run"], None)
            require(item and item["journal_sha256"] == row["journal_sha256"] and row["isolated"]
                    and row["model"] == stage["model_digest"], "Unmatched web attempt")
            if row["sha256"] != profile["sample_sha256"]:
                require(item["candidates"] == 0, "Unexpected archive candidate on .NET")
                continue
            require(item["run"] == original["run"] and item["candidates"] == 1
                    and re.fullmatch(r"ev_[0-9a-f]{16}", item["eid"]), "Different Python source")
            counts = item["original"]
            require(counts and all(type(n) is int and 0 <= n < len(wanted) for n in counts)
                    and sum(counts) >= len(wanted), "Inconsistent request coverage")
            covered = {n for a, b in item["grouped"] for n in wanted if a <= n <= b}
            require(covered == wanted, "Missing A29 rows")
            rows.append({"run": item["run"], "requests": len(counts), "best": max(counts), "grouped": len(covered)})
            if batch == FIELD_BATCH:
                latest = item
    require(not records and len(rows) == len(COHORTS) and stage["source_run"] == latest["run"]
            and stage["source_journal_sha256"] == latest["journal_sha256"], "Wrong stage source")
    selected = {c["technique_id"]: c["source"] for c in stage["selected"]}
    metrics = stage["metrics"]
    require(set(selected) == {"T1555.003", TECHNIQUE} and len(stage["selected"]) == metrics["model_calls"] == 2
            and selected[TECHNIQUE] == [{"evidence_id": latest["eid"], "line": a, "end_line": b}
                                       for a, b in latest["grouped"]], "Different Qwen citations")
    graph = data["graph"]
    require(graph["write_archive"] == "partial" and graph["unresolved"] == "file_presence_at_archive_time"
            and graph["complete_paths"] == 0, "Unsupported full path")
    return {"run": latest["run"], "eid": latest["eid"], "journal_sha256": latest["journal_sha256"],
            "rows": rows, "required": required, "count": len(wanted), "technique": TECHNIQUE,
            "model_calls": metrics["model_calls"], "elapsed_s": metrics["elapsed_s"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--replay", action="store_true", help="Compare recorded private VM and Qwen journals")
    actions.add_argument("--export", action="store_true", help="Build the public receipt from the private journals")
    args = parser.parse_args()
    data = collect() if args.export else read(PUBLIC)
    result = dashboard(data)
    if args.replay:
        require(collect() == data, "Private replay differs from public receipt")
    if args.export:
        dump_json(PUBLIC, data)
    print(json.dumps(result, indent=2))
