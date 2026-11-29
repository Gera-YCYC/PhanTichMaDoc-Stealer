"""Reproduce the preregistered three-attempt repeat on the upstream Instaloader release."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
import re

from eval.bytecode_recovery import trace
from eval.model_identity import audit
from eval.release_scan import ROOT
from eval.stability import claim_key
from lab_web.cases import records_for
from stealer_agent.journal import canonical, dump_json, verified_entries

PLAN = ROOT / "eval/corpora/instaloader-repeat-v1.json"
PUBLIC = ROOT / "deliverables/real-demo-evidence/instaloader-repeat.json"
RUN = re.compile(r"[0-9]{8}T[0-9]{6}_[0-9a-f]{8}")


def selected_runs(plan):
    starts = []
    for path in (ROOT / "runs").glob("*/events.jsonl"):
        run = path.parent.name
        if not RUN.fullmatch(run):
            continue
        with path.open("rb") as stream:
            first = stream.readline()
        if first:
            event = json.loads(first)
            if event["event"] == "run_started" and event["sample"] == plan["sample"]:
                starts.append((datetime.fromisoformat(event["timestamp"]), run))
    ordered = [run for _, run in sorted(starts)]
    start = ordered.index(plan["initial_run"])
    series = ordered[start:start + 3]
    if len(series) != 3:
        raise ValueError(f"Only {len(series)} of the three scheduled attempts exist")
    return series


def collect_run(run, plan):
    identity = audit(run, include_choices=True)
    if any(identity[k] != plan[k] for k in (
        "sample", "sample_sha256", "model_digest", "source_sha256", "other_config_sha256", "neutral_id"
    )):
        raise ValueError(f"Attempt {run} differs from the preregistered configuration")
    proof = trace(run)
    report = json.loads((ROOT / "runs" / run / "report.private.json").read_bytes())
    records = records_for(run)
    original = {}
    with (ROOT / "runs" / run / "events.jsonl").open("rb") as stream:
        for event in verified_entries(stream):
            if event["event"] != "observation":
                continue
            obs = event["raw"]
            if obs["status"] == "ok" and obs["tool"] == "disassemble_python":
                if obs["output_sha256"] != proof["bytecode"] or obs["sample_sha256"] != plan["sample_sha256"]:
                    raise ValueError("Disassembly identity changed")
                for line in obs["lines"]:
                    if original.setdefault(line["line"], line["text"]) != line["text"]:
                        raise ValueError("Conflicting lines returned by VM")
    claims = []
    for claim in report["analysis"]["claims"]:
        spans = []
        for ref in claim["evidence"]:
            record = records[ref["evidence_id"]]
            start, end = ref["line"], ref["end_line"]
            lines = record["line_map"]
            if (record["sample_sha256"] != plan["sample_sha256"] or start > end or
                    ref["quote"] != "\n".join(lines[i] for i in range(start, end + 1))):
                raise ValueError(f"{run} {claim['id']} cites different bytes")
            if record["tool"] == "disassemble_python":
                if record["output_sha256"] != proof["bytecode"] or any(
                        original.get(i) != lines[i] for i in range(start, end + 1)):
                    raise ValueError("Cited disassembly differs from the VM read")
                spans.append([start, end])
        claims.append({"id":claim["id"], "key":list(claim_key(claim)), "bytecode_ranges":spans})
    dispatches = [step for step in identity["react_choices"] if step["dispatch"]]
    if any(not s["allowed_actions"] or not s["observation"] for s in dispatches):
        raise ValueError("Missing tool alternatives or return from VM")
    return {"run":run, "journal":proof["journal"], "source":proof["source"], "model":proof["model"],
            "sample_sha256":proof["sha256"], "config":proof["config"], "neutral_id":identity["neutral_id"],
            "status":proof["status"], "verdict":proof["verdict"], "bytecode":proof["bytecode"],
            "reads":proof["reads"], "total_lines":proof["lines"], "claims":claims,
            "dispatches_with_choice":sum(s["allowed_actions"] > 1 for s in dispatches),
            "dispatches_one_tool":sum(s["allowed_actions"] == 1 for s in dispatches),
            "metrics":{k:report["metrics"][k] for k in (
                "tool_calls", "tool_errors", "model_calls", "elapsed_s", "prompt_tokens", "completion_tokens",
                "model_vram_bytes_after_run", "host_peak_rss_bytes", "api_cost_usd")}}


def overlap(sets):
    common, union = set.intersection(*sets), set.union(*sets)
    return {"common":len(common), "union":len(union), "ratio":len(common)/len(union) if union else None}


def score(data, receipt_dir=PUBLIC.parent):
    plan = json.loads(PLAN.read_bytes())
    rows = data["attempts"]
    if (data["plan_sha256"] != sha256(PLAN.read_bytes()).hexdigest() or len(rows) != 3
            or (rows[0]["run"], rows[0]["journal"]) != (plan["initial_run"], plan["initial_journal_sha256"])
            or len({r["run"] for r in rows}) != 3 or len({r["journal"] for r in rows}) != 3):
        raise ValueError("Invalid series of attempts")
    for row in rows:
        if not RUN.fullmatch(row["run"]):
            raise ValueError("Invalid run ID")
        receipt = json.loads((receipt_dir / f"web-{row['run']}.json").read_bytes())
        keys_hash = sha256(canonical(sorted(
            sha256(canonical(c["key"])).hexdigest() for c in row["claims"]
        ))).hexdigest()
        if (row["model"] != plan["model_digest"] or row["sample_sha256"] != plan["sample_sha256"]
                or row["source"] != plan["source_sha256"] or row["config"] != plan["other_config_sha256"]
                or row["neutral_id"] is not True or not row["status"].startswith("completed")
                or row["dispatches_with_choice"] + row["dispatches_one_tool"] != row["metrics"]["tool_calls"]
                or receipt["evidence_kind"] != "upstream-source-control-local-slm-vm"
                or receipt["run"] != row["run"] or receipt["sample"] != plan["sample"]
                or not all(receipt["vm_isolation"].get(k) is True for k in ("vm_hardware", "no_default_gateway"))
                or keys_hash != receipt["accepted_claim_keys_sha256"]
                or len(row["claims"]) != receipt["accepted_claims"]
                or any(receipt[k] != row[v] for k,v in (
                    ("journal_sha256","journal"), ("model_digest","model"), ("sha256","sample_sha256"),
                    ("source_manifest_sha256","source"), ("status","status"), ("verdict","verdict")))
                or any(v != receipt["metrics"][k] for k,v in row["metrics"].items())):
            raise ValueError("Unmatched course conditions or public receipt")
        if any(not 1 <= a <= b <= row["total_lines"] for c in row["claims"] for a,b in c["bytecode_ranges"]):
            raise ValueError("Invalid citation coordinates")
    keys = [{tuple(c["key"]) for c in row["claims"]} for row in rows]
    spans = [{(row["bytecode"],a,b) for c in row["claims"] for a,b in c["bytecode_ranges"]} for row in rows]
    sequences = [tuple((r["bytecode"], read["page"]) for read in r["reads"]) for r in rows]
    return {"claims":overlap(keys), "citations":overlap(spans), "pages":overlap([set(s) for s in sequences]),
            "same_page_order":len(set(sequences)) == 1, "correct_verdicts":sum(r["verdict"]=="benign" for r in rows),
            "verdict_agreement":len({r["verdict"] for r in rows}) == 1}


def collect():
    plan = json.loads(PLAN.read_bytes())
    return {"plan_sha256":sha256(PLAN.read_bytes()).hexdigest(),
            "attempts":[collect_run(run, plan) for run in selected_runs(plan)]}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--collect", action="store_true")
    mode.add_argument("--verify-private", action="store_true")
    args = cli.parse_args()
    data = collect() if args.collect else json.loads(PUBLIC.read_bytes())
    result = score(data)
    if args.verify_private and data != collect():
        raise ValueError("Stored series differs from original VM/model journals")
    if args.collect:
        if PUBLIC.exists() and data != json.loads(PUBLIC.read_bytes()):
            raise ValueError("Published series already exists with different results")
        dump_json(PUBLIC, data)
    print(json.dumps(result, indent=2))
