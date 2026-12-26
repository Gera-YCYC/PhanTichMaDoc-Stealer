"""Recount two Python and one .NET demo reports and retain interrupted Python runs."""
import argparse
from collections import Counter
import json
from math import ceil
import re

from eval.archive_operations import links
from eval.consecutive_runs import comparison_reasons, digest as object_digest, overlap, series
from eval.verdict_reference import expected_verdict
from eval.vm_input_runs import require
from eval.web_report_exposure import events, reconstruct
from eval.web_v5_review import (
    EVIDENCE, FIELD_REVIEW, PROFILES, REVIEW, ROOT, WRITER_REVIEW, check_case,
    checked_review, component_grades, digest, gap_groups, read, score,
)
from lab_web.cases import RUN
from stealer_agent.copy_source import contradicts_copy_source


OUT = EVIDENCE / "demo-review.json"
DOTNET = "20261220T182556_70f6ec2f"
FIRST = "20261220T194939_0453aef6"
START = "20261220T173258_8e6805e6"
LAST = "20261221T032403_1f81d848"
PROFILE = PROFILES["python"]
FORMAT = "development_technical_review"
MAIL = {"C34": "PY24-A20", "C35": "PY24-A21", "C44": "PY24-A20", "C45": "PY24-A21"}
FILTER = ROOT / "stealer_agent/copy_source.py"
METRICS = ("tool_calls", "tool_errors", "model_calls", "elapsed_s", "prompt_tokens", "completion_tokens",
           "api_cost_usd", "host_peak_rss_bytes", "model_vram_bytes_after_run")


def timeline():
    """Walk overlapping triples to keep every intervening attempt, including interruptions."""
    anchor = START
    rows = []
    while True:
        window = series(anchor)
        require(window["sample_sha256"] == read(PROFILE)["sample_sha256"], "Unexpected sample")
        batch = window["attempts"]
        for trial in batch[1:] if rows else batch:
            rows.append({key: trial[key] for key in ("run", "source", "config", "vm", "model", "isolated", "status")})
            rows[-1]["keys"] = sorted({c["key"] for c in trial["claims"]})
            if trial["run"] == LAST:
                return rows
        anchor = batch[-1]["run"]
        require(len(batch) == 3 and anchor < LAST, "Missing end of the demo interval")


def stability_windows(rows, trials):
    ids = [row["run"] for row in rows]
    require(len(ids) == 9 and ids[0] == START and ids == sorted(set(ids))
            and all(RUN.fullmatch(run) for run in ids), "Incomplete or reordered demo interval")
    for row in rows:
        require(row["keys"] == sorted(set(row["keys"])) and all(
            re.fullmatch("[0-9a-f]{64}", key) for key in row["keys"]), "Invalid claim keys")
    for trial, row in zip(trials, rows[-3:]):
        require(all(row[key] == trial[key] for key in row if key != "keys"), "Inconsistent demo interval")
    windows = []
    for start in range(len(rows) - 2):
        batch = rows[start:start + 3]
        reasons = comparison_reasons(batch)
        score = None if reasons else overlap([set(row["keys"]) for row in batch])
        windows.append({"runs": ids[start:start + 3], "reasons": reasons, "score": score})
    return windows


def report_stats(log):
    report = log[-1]["result"]
    config = dict(log[0]["config"])
    require(config.pop("expected_sample_sha256") == report["sample_sha256"], "Unexpected input digest")
    analysis = report["analysis"]
    return {
        "settings": object_digest(config),
        "claims": len(analysis["claims"]), "rejected": len(analysis["rejected_claims"]),
        "metrics": {key: report["metrics"][key] for key in METRICS},
        "flagged": [c["id"] for c in analysis["claims"] if contradicts_copy_source(c)],
    }


def dotnet_attempt():
    result = series(DOTNET)
    trial = result["attempts"][0]
    log = events(DOTNET)
    return {
        **{key: trial[key] for key in ("run", "source", "config", "vm", "model", "isolated", "status", "verdict")},
        **report_stats(log),
        "sha256": result["sample_sha256"],
        "journal_sha256": digest(ROOT / "runs" / DOTNET / "events.jsonl"),
        "argument_context": log[-1]["result"]["analysis"]["argument_context_claim_ids"],
    }


def attempts():
    """Read the next attempts in chronological order, including the missing terminal event."""
    result = series(FIRST)
    rows = []
    for trial in result["attempts"]:
        run = trial["run"]
        entry = {key: trial[key] for key in ("run", "source", "config", "vm", "model", "isolated", "status", "verdict")}
        entry["sha256"] = result["sample_sha256"]
        path = ROOT / "runs" / run / "events.jsonl"
        entry["journal_sha256"] = digest(path)
        if trial["status"].startswith("completed"):
            log = events(run)
            decisions = {}
            for event in log:
                if event["event"] == "operation_review_decision":
                    decisions[event["claim_id"]] = event["selected"]
                if event["event"] == "flow_review_decision":
                    decisions[event["claim_id"]] = event["decision"]["supported"]
            require(all(decisions.get(key) is True for key in MAIL), "MIME decisions are missing")
            entry.update(report_stats(log))
            entry["links"] = links(reconstruct(log), result["sample_sha256"])
        rows.append(entry)
    return rows


def evaluate(data, *, private=False):
    require(data["scope"] == FORMAT and data["human_reviewers"] == 0
            and data["donor_sha256"] == digest(FIELD_REVIEW)
            and data["filter_sha256"] == digest(FILTER),
            "Different grade source, filter or scope")
    trials = data["attempts"]
    ids = [row["run"] for row in trials]
    require(len(trials) == 3 and len(set(ids)) == 3 and ids == sorted(ids)
            and ids[0] == FIRST and ids[-1] == LAST and set(data["cases"]) == {*ids[:2], DOTNET}
            and all(t["sha256"] == read(PROFILE)["sample_sha256"]
                    and re.fullmatch("[0-9a-f]{64}", t["journal_sha256"]) for t in trials)
            and trials[2]["status"] == "no_terminal_event" and trials[2]["verdict"] is None,
            "Expected two reports and one incomplete attempt")
    net = data["dotnet"]
    require(net["run"] == DOTNET and re.fullmatch("[0-9a-f]{64}", net["journal_sha256"]),
            "Wrong .NET attempt")
    windows = stability_windows(data["timeline"], trials)
    require([row["score"] for row in windows] == data["window_scores"], "Different stability measurements")
    if private:
        require(attempts() == trials, "Local attempt sequence or evidence differs")
        require(dotnet_attempt() == net, "Different .NET report")
        require(timeline() == data["timeline"], "Earlier attempt sequence or claim keys differ")
    require(trials[0]["config"] == trials[1]["config"], "Different Python configuration")
    for key in ("model", "source", "settings", "vm"):
        require(trials[0][key] and trials[0][key] == trials[1][key] == net[key], "Different completed run conditions")
    baseline = checked_review(field=True, private=private)
    seen = {}
    output = []
    for trial in [*trials[:2], net]:
        require(trial["isolated"] and trial["status"].startswith("completed"), "Unverified run")
        run = trial["run"]
        name = "gomorrah" if run == DOTNET else "python"
        reference = set(baseline["scores"][name]["final"]["matched"])
        case = data["cases"][run]
        units = check_case(name, case, trial, private, component=component_grades(name, REVIEW),
                           writer=component_grades(name, WRITER_REVIEW))
        claims = case["claims"]
        for row in claims:
            grade = (row["label"], row["units"], row["errors"])
            require(seen.setdefault(row["signature"], grade) == grade, "Conflicting repeated assessment")
        kept = {row["id"]: row for row in claims if row["kept"]}
        if run == DOTNET:
            prior = {c["id"]: c for c in baseline["cases"][name]["claims"]}
            for cid in ("C44", "C45"):
                require(cid in kept and not prior[cid]["kept"]
                        and all(kept[cid][k] == prior[cid][k] for k in ("signature", "label", "units", "spans"))
                        and cid in net["argument_context"], "Different argument evidence")
        else:
            require(all(key in kept and unit in kept[key]["units"] for key, unit in MAIL.items()),
                    "Missing attachment or message reference")
        flagged = set(trial["flagged"])
        require(len(flagged) == len(trial["flagged"]) and flagged <= kept.keys(), "Unexpected filter decision")
        replay = score([row for cid, row in kept.items() if cid not in flagged], units)
        scores = {"raw": score(claims, units), "final": score(list(kept.values()), units)}
        if private:
            require(case["gaps"] == gap_groups(name, case, scores), "Different missing evidence")
        final = scores["final"]
        gaps = case["gaps"]
        matched = set(final["matched"])
        require(sorted(u for group in gaps.values() for u in group) == final["missed"]
                and set(gaps.get("lost_at_review", [])) == set(scores["raw"]["matched"]) - matched,
                "Incorrect coverage of missed items")
        output.append({
            "run": run, **scores, "gained": sorted(matched - reference), "lost": sorted(reference - matched),
            "sample": name, "reference_count": len(units), "baseline": len(reference),
            "gaps": gaps, "links": trial.get("links"),
            "verdict": trial["verdict"], "expected": expected_verdict(ROOT, trial["sha256"]),
            "flagged": trial["flagged"], "replay": replay,
            "metrics": trial["metrics"],
            "origins": dict(Counter(c["origin"] for c in claims)),
            "review": [{k: c[k] for k in ("id", "kind", "kept", "label", "origin", "units", "spans", "reason")
                        if k in c} for c in claims],
        })
    require(data["scores"] == [{key: r[key] for key in ("raw", "final", "replay")} for r in output],
            "Stored score differs from the technical grades")
    # Pairing one .NET attempt with either Python attempt must yield the same
    # coverage. Do not take a union across retries or double the denominator.
    first, second, dotnet = output
    require(first["final"]["matched"] == second["final"]["matched"], "Different Python coverage")
    covered = sum(report["final"]["atomic"]["correct"] for report in (first, dotnet))
    total = first["reference_count"] + dotnet["reference_count"]
    coverage = {"matched": covered, "total": total, "recall": covered / total,
                "needed": max(0, ceil(total * 0.70) - covered)}
    return {"scope": FORMAT, "reports": output, "incomplete": ids[2], "stability": None,
            "coverage": coverage, "windows": windows}


def published(*, private=False):
    from eval.demo_grounding import checked_receipt, paired_scores, reviewed_scores

    data = read(OUT)
    result = evaluate(data, private=private)
    decisions = checked_receipt(data, private)
    for report in result["reports"]:
        run = report["run"]
        kept = {c["id"]: c for c in data["cases"][run]["claims"] if c["kept"]}
        units = dict.fromkeys(report["final"]["matched"] + report["final"]["missed"])
        report["grounding_replay"] = reviewed_scores(decisions[run], kept, units)
    first, second, dotnet = result["reports"]
    result["pairs"] = [paired_scores(row, dotnet) for row in (first, second)]
    return result


def compare_searches():
    """Check which demo searches can be compared to the earlier VM experiment."""
    from eval.ranker_consensus import replay
    from eval.ranker_vm_study import audit, session_plan, source_study
    from stealer_agent.journal import canonical

    def signatures(case):
        # Ignore chronology only when comparing cumulative retrieval coverage.
        return Counter(canonical({k: v for k, v in row.items() if k != "step"}) for row in case["searches"])

    study = source_study()
    combined = replay(audit(private=True))
    review = read(FIELD_REVIEW)
    original, saved = session_plan(review, study)
    results = {}
    for run, case in read(OUT)["cases"].items():
        name = "gomorrah" if run == DOTNET else "python"
        plan, current = session_plan({"cases": {name: case}}, study)
        before, after = original["cases"][name], plan["cases"][name]
        same_source = all(before[k] == after[k] for k in ("sample_sha256", "output_sha256"))
        old, new = signatures(saved[name]), signatures(current[name])
        comparable = same_source and old == new and saved[name]["fixed"] == current[name]["fixed"]
        row = {"same_source": same_source, "identical_searches": sum((old & new).values()),
               "searches": sum(new.values()), "same_retrieval_set": comparable}
        if comparable:
            missing = set(case["gaps"]["missing_from_retrieval"])
            baseline = set(review["cases"][name]["gaps"]["missing_from_retrieval"])
            require(missing == baseline, "Demo and original retrieval gaps differ")
            gained = combined[name]["scores"]["consensus"]["gained"]
            row["overlap_with_gained"] = sorted(missing.intersection(gained))
        results[run] = row
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    result = published(private=args.verify_private)
    for report in result["reports"]:
        print(report["run"], json.dumps(report["final"]["atomic"]), report["final"]["claims"])
        print("Saved claims with current checks:", report["grounding_replay"]["score"]["atomic"])
    for pair in result["pairs"]:
        print("One run per sample:", json.dumps(pair))
    print(result["incomplete"], "no_terminal_event, stability unavailable")
    if args.verify_private:
        print("Archived retrieval overlap only. Report scores unchanged.")
        for run, comparison in compare_searches().items():
            print(run, json.dumps(comparison))
