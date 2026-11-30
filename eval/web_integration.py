"""Measure one frozen build on a .NET stealer, a Python stealer and a clean control."""
import argparse
from collections import Counter
from hashlib import sha256
import json

from eval.consecutive_runs import measure, started
from eval.verdict_reference import expected_verdict
from lab_web.cases import ROOT, RUN, directory, read, samples
from scripts.report_experiment_receipt import additional_measurements
from stealer_agent.journal import canonical, dump_json

PLAN = ROOT / "eval/corpora/web-integration-v1.json"
PUBLIC = ROOT / "deliverables/real-demo-evidence/web-integration-v1.json"
METRICS = ("model_calls", "tool_calls", "tool_errors", "elapsed_s", "prompt_tokens",
           "completion_tokens", "api_cost_usd", "host_peak_rss_bytes", "model_vram_bytes_after_run")


def first_attempts(plan):
    anchor = plan["historical_anchor"]
    paths = sorted(p / "events.jsonl" for p in directory(anchor).parent.iterdir()
                   if RUN.fullmatch(p.name) and p.name >= anchor and (p / "events.jsonl").is_file())
    attempts = {}
    for path in paths:
        event = started(path)
        for name, digest in plan["samples"]:
            if event["sample"] == name or event["config"].get("expected_sample_sha256") == digest:
                attempts.setdefault(name, path)
    selected = [attempts[name] for name, _ in plan["samples"]]
    if selected[0].parent.name != anchor or selected != sorted(selected):
        raise ValueError("Attempts differ from planned order")
    return selected


def collect(plan):
    rows = []
    for (name, digest), log in zip(plan["samples"], first_attempts(plan), strict=True):
        first = started(log)
        cfg = first["config"]
        if cfg["expected_sample_sha256"] != digest or not cfg["neutral_sample_id"]:
            raise ValueError("Wrong input or registry name exposed")
        # The evidence-kind label is run metadata. Exclude only the two file-specific fields.
        settings = {k: v for k, v in cfg.items() if k not in {"expected_sample_sha256", "evidence_kind"}}
        result = measure(log, digest)
        row = {k: result[k] for k in ("run", "model", "vm", "source", "isolated", "status", "journal_tip", "verdict")}
        row.update(sample=name, sha256=digest, config_sha256=sha256(canonical(settings)).hexdigest(),
                   journal_sha256=sha256(log.read_bytes()).hexdigest(), expected=expected_verdict(ROOT, digest),
                   branch=samples()[name]["branch"], metrics={}, calls={}, claims=None, rejected=None, yara=[])
        if result["journal_tip"]:
            report = read(log.with_name("report.private.json"))
            metrics = report["metrics"]
            actions, replies, observations = Counter(), Counter(), Counter()
            with log.open(encoding="utf-8") as stream:
                for line in stream:
                    e = json.loads(line)
                    if e["event"] == "action_dispatched":
                        actions[e["action"]] += 1
                    elif e["event"] == "observation":
                        observations[e["raw"]["status"]] += 1
                    elif e["event"] == "model_response":
                        replies[e["phase"]] += 1
            if (sum(replies.values()) != metrics["model_calls"] or sum(actions.values()) != metrics["tool_calls"]
                    or sum(observations.values()) != sum(actions.values())):
                raise ValueError("Journal and reported call counts differ")
            analysis = report["analysis"]
            measurements = additional_measurements(log.parent, report, row["journal_sha256"])
            row.update(metrics={k: metrics.get(k) for k in METRICS}, calls=dict(actions), react_steps=replies["react"],
                       observations=dict(observations), claims=len(analysis["claims"]),
                       claims_with_raw_citation=sum(any(s["quote_match"] == "raw" for s in c["spans"])
                                                    for c in result["claims"]),
                       rejected=len(analysis.get("rejected_claims", [])), distinct_tools=report["successful_tools"],
                       missing_roles=analysis.get("verdict_support_missing"),
                       yara=[{k: scan[k] for k in ("rule_sha256", "matched", "scan_journal_sha256")}
                             for scan in measurements.get("subsequent_vm_yara_scans", [])])
        rows.append(row)
    return {"plan_sha256": sha256(PLAN.read_bytes()).hexdigest(), "attempts": rows}


def summary(data=None):
    data = read(PUBLIC) if data is None else data
    plan = read(PLAN)
    rows = data["attempts"]
    if (data["plan_sha256"] != sha256(PLAN.read_bytes()).hexdigest()
            or [[r["sample"], r["sha256"]] for r in rows] != plan["samples"]
            or rows[0]["run"] != plan["historical_anchor"] or len({r["run"] for r in rows}) != len(rows)):
        raise ValueError("Receipt no longer matches the planned cases")
    for r in rows:
        if not r["expected"] or r["expected"] != expected_verdict(ROOT, r["sha256"]):
            raise ValueError("Wrong external file disposition")
        if r["journal_tip"] and (sum(r["calls"].values()) != r["metrics"]["tool_calls"]
                                  or sum(r["observations"].values()) != sum(r["calls"].values())):
            raise ValueError("Missing calls or observations")
    comparable = len({r["config_sha256"] for r in rows}) == 1 and all(
        r["isolated"] and (r["model"], r["source"], r["vm"]) ==
        (plan["model_digest"], plan["source_digest"], plan["vm_digest"]) for r in rows)
    finished = [r for r in rows if r["journal_tip"] and r["status"].startswith("completed")]
    return {"attempts": rows, "same_build": comparable, "completed": len(finished),
            "correct_verdicts": sum(r["verdict"] == r["expected"] for r in finished), "total": len(rows)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--collect", action="store_true")
    mode.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    if args.collect or args.verify_private:
        observed = collect(read(PLAN))
        summary(observed)
        if args.collect and not PUBLIC.exists():
            dump_json(PUBLIC, observed)
        if read(PUBLIC) != observed:
            raise ValueError("Published receipt differs from private journals")
    result = summary()
    print(json.dumps({k: v for k, v in result.items() if k != "attempts"}))
