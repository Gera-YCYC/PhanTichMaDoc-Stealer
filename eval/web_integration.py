"""Measure one frozen build on a .NET stealer, a Python stealer and a clean control."""
import argparse
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json

from eval.consecutive_runs import measure, started
from eval.coursework_gates import summarize_efficiency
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


def collect(plan, *, plan_file=PLAN):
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
    report = {"plan_sha256": sha256(plan_file.read_bytes()).hexdigest(), "attempts": rows}
    if plan.get("earlier_attempts"):
        report["earlier_attempts"] = []
        for start in plan["earlier_attempts"]:
            if not RUN.fullmatch(start["run"]) or start["run"] >= plan["historical_anchor"]:
                raise ValueError("Invalid pre-cohort run")
            log = directory(start["run"]) / "events.jsonl"
            earlier = measure(log, plan["samples"][0][1])
            if (sha256(log.read_bytes()).hexdigest() != start["journal_sha256"]
                    or earlier["sample"] != plan["samples"][0][0]
                    or earlier["status"] != start["status"] or not earlier["isolated"]
                    or (earlier["model"], earlier["source"], earlier["vm"]) !=
                    (plan["model_digest"], plan["source_digest"], plan["vm_digest"])):
                raise ValueError("Earlier attempt differs from the declared run")
            entries = [json.loads(line) for line in log.read_bytes().splitlines()]
            errors = [e["error"] for e in entries if e["event"] == "run_error"]
            if not any("HTTP Error 500" in error for error in errors) or any(
                e["event"] in ("action_dispatched", "model_response") for e in entries
            ):
                raise ValueError("Unexpected warm-up failure")
            report["earlier_attempts"].append(start)
    return report


def summary(data=None, *, plan_file=PLAN):
    data = read(PUBLIC) if data is None else data
    plan = read(plan_file)
    rows = data["attempts"]
    if data.get("earlier_attempts", []) != plan.get("earlier_attempts", []):
        raise ValueError("Missing pre-cohort attempt")
    if (data["plan_sha256"] != sha256(plan_file.read_bytes()).hexdigest()
            or [[r["sample"], r["sha256"]] for r in rows] != plan["samples"]
            or rows[0]["run"] != plan["historical_anchor"] or len({r["run"] for r in rows}) != len(rows)):
        raise ValueError("Receipt no longer matches the planned cases")
    if len(rows) != 3 or len({r["sha256"] for r in rows}) != len(rows):
        raise ValueError("Each batch requires three distinct inputs")
    for r in rows:
        if not r["expected"] or r["expected"] != expected_verdict(ROOT, r["sha256"]):
            raise ValueError("Wrong external file disposition")
        if r["journal_tip"] and (sum(r["calls"].values()) != r["metrics"]["tool_calls"]
                                  or sum(r["observations"].values()) != sum(r["calls"].values())):
            raise ValueError("Missing calls or observations")
        if r["status"].startswith("completed"):
            if not r["journal_tip"] or not r["journal_sha256"] or not r["config_sha256"]:
                raise ValueError("Missing journal or settings for a completed run")
            if not 0 <= r["claims_with_raw_citation"] <= r["claims"]:
                raise ValueError("Invalid number of cited claims")
            if any(tool not in r["calls"] for tool in r["distinct_tools"]):
                raise ValueError("Tool absent from the call log")
            if sum(r["observations"].values()) - r["observations"].get("ok", 0) != r["metrics"]["tool_errors"]:
                raise ValueError("Tool error count differs from the observation log")
    comparable = len({r["config_sha256"] for r in rows}) == 1 and all(
        r["isolated"] and (r["model"], r["source"], r["vm"]) ==
        (plan["model_digest"], plan["source_digest"], plan["vm_digest"]) for r in rows)
    finished = [r for r in rows if r["journal_tip"] and r["status"].startswith("completed")]
    correct = sum(r["verdict"] == r["expected"] for r in finished)
    result = {"attempts": rows, "same_build": comparable, "completed": len(finished),
              "correct_verdicts": correct, "total": len(rows)}
    if plan.get("earlier_attempts"):
        # The plan records an incomplete first start on the control, before the retry anchor.
        if any(r["status"] != "incomplete" or r["run"] >= rows[0]["run"] for r in plan["earlier_attempts"]):
            raise ValueError("Invalid pre-cohort outcome")
        result["first_attempt_correct"] = sum(
            r["verdict"] == r["expected"] for r in finished if r["run"] != rows[0]["run"]
        )
    return result


def dashboard_batches():
    """Read fixed public receipts only. Each row belongs to exactly one source version."""
    batches = []
    for slug, label in (
        ("field-20261220", "20/12 · Đối số tại lời gọi .NET"),
        ("writer-20261220", "20/12 · Kiểm chứng đối số ghi tệp"),
        ("component-v5-20261214", "14/12 · Sau sửa nhận diện ASP.NET"),
        ("recheck-20261214", "14/12 · Trước sửa nhận diện ASP.NET"),
        ("integration-v1", "30/11 · Bản bàn giao"),
    ):
        receipt = PUBLIC.with_name(f"web-{slug}.json")
        if not receipt.is_file():
            continue
        data = read(receipt)
        result = summary(data, plan_file=PLAN.with_name(receipt.name))
        result["earlier_attempts"] = data.get("earlier_attempts", [])
        completed = [row for row in result["attempts"] if row["status"].startswith("completed")]
        counts = set()
        measurements = []
        for row in completed:
            counts.update(row["distinct_tools"])
            measurements.append({**row["metrics"], "model": row["model"], "steps": row["react_steps"]})
        batches.append({
            **result,
            "id": slug,
            "label": label,
            "successful_tools": sorted(counts),
            "claims": sum(r["claims"] for r in completed),
            "cited": sum(r["claims_with_raw_citation"] for r in completed),
            "elapsed_mean_s": summarize_efficiency(measurements)["averages"]["elapsed_s"],
        })
    return batches


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=PLAN)
    parser.add_argument("--receipt", type=Path, default=PUBLIC)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--collect", action="store_true")
    mode.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    if args.collect or args.verify_private:
        observed = collect(read(args.plan), plan_file=args.plan)
        summary(observed, plan_file=args.plan)
        if args.collect and not args.receipt.exists():
            dump_json(args.receipt, observed)
        if read(args.receipt) != observed:
            raise ValueError("Published receipt differs from private journals")
    result = summary(read(args.receipt), plan_file=args.plan)
    print(json.dumps({k: v for k, v in result.items() if k != "attempts"}))
