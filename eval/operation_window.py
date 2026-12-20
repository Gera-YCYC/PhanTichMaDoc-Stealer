"""Recheck fixed web search requests using the isolated static VM."""

import argparse
import json
import re
import time

from eval.web_v5_review import (
    BATCH, FIELD_BATCH, FIELD_REVIEW, ROOT, PROFILES, REVIEW, digest, events, read, require, source_id,
)
from eval.web_report_exposure import required_rows
from scripts.replay_card_report import reconstruct
from stealer_agent.journal import Journal, verify_journal, record_model_request, dump_json
from stealer_agent.model_projection import ModelEvidenceView
from stealer_agent.operation_assertions import catalog
from stealer_agent.operation_review import review_entries
from stealer_agent.flow_review import review
from stealer_agent.security import guard_observation
from stealer_agent.telemetry import available_memory_bytes
from stealer_agent.transport import ToolClient, OllamaClient

CONFIG = ROOT / "config/host.web.example.json"
STUDY = ROOT / "private/operation-window"
CASES = ("python", "gomorrah")


def sources(case, *, archive=False):
    row = read(FIELD_BATCH if archive else BATCH)["attempts"][CASES.index(case) + 1]
    log = events(row["run"])
    require(digest(ROOT / "runs" / row["run"] / "events.jsonl") == row["journal_sha256"], "Source hash")
    require(log[-1]["event"] == "run_finished" and log[-1]["result"]["sample_sha256"] == row["sha256"],
            "Unexpected endpoint")
    if archive:
        settings = log[0]["config"]
        require(all(settings.get(k) == v for k, v in read(CONFIG).items() if k != "token_env"),
                "Search or model configuration changed")
    return row, log


STATIC = {"identify", "unpack_pyinstaller", "decompile_python", "disassemble_python",
          "decode_python_literals", "decompile_dotnet", "search_evidence"}


def steps(case, row, log, exchange):
    """Rebind ephemeral IDs from fresh responses, preserving the registered action arguments."""
    observations = {e["step"]: e["raw"] for e in log if e["event"] == "observation"}
    ids, outputs = {}, {}
    for action in log:
        if action["event"] != "action_dispatched":
            continue
        step, name, args = action["step"], action["action"], dict(action["arguments"])
        require(name in STATIC and args["sample"] == row["sample"], "Unexpected action")
        if "evidence_id" in args:
            args["evidence_id"] = ids[args["evidence_id"]]
        result = exchange(case, step, name, args)
        old = observations[step]
        require(result["sample_sha256"] == row["sha256"] and result["status"] == old["status"]
                and result["tool"] == old["tool"], f"Different result at {case} {step}")
        if name == "search_evidence":
            require(result["evidence_id"] == args["evidence_id"]
                    and result["output_sha256"] == outputs[args["evidence_id"]], "Source changed")
        else:
            if name == "decode_python_literals":
                # The first line of the decoder header embeds the disassembly's session ID.
                old_header = old["lines"][0]["text"]
                parent = action["arguments"]["evidence_id"]
                require(parent in old_header and old_header.replace(parent, ids[parent])
                        == result["lines"][0]["text"], "Different decoder header")
                require(old["lines"][1:] == result["lines"][1:], "Different decoder page")
            else:
                require(result["output_sha256"] == old["output_sha256"], "Different primary source")
            ids[old["evidence_id"]] = result["evidence_id"]
            outputs[result["evidence_id"]] = result["output_sha256"]
        yield step, name, old, result


def collect(directory, *, archive=False):
    cfg = read(CONFIG)
    client = ToolClient(cfg, (ROOT / "config/lab.token").read_text().strip())
    health = client.inspect()
    require(STATIC.issubset(health["tools"]), "Missing VM tools")
    details = {}
    if archive:
        verification = read(ROOT / "evidence/local/lab-verification.json")
        files = verification["host_source"]
        require(verification["source_matches_vm"] and not verification["vm"]["default_routes"]
                and files and files == verification["vm"]["source"]
                and all(digest(ROOT / name) == expected for name, expected in files.items())
                and verification["health"] == health, "Verify the current isolated VM and source before collecting")
        details["source"] = files
    journal = Journal(directory / "retrieval")
    journal.append("retrieval_started", health=health, config_sha256=digest(CONFIG), **details)

    def exchange(case, step, name, args):
        result = client.call(name, args)
        journal.append("retrieved", case=case, step=step, tool=name, arguments=args, result=result)
        return result

    for case in CASES:
        row, log = sources(case, archive=archive)
        count = sum(1 for _ in steps(case, row, log, exchange))
        print(case, "VM calls", count, flush=True)
    journal.append("retrieval_complete")
    verify_journal(journal.path)


def load_events(path):
    verify_journal(path)
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def primary(facts):
    return [{k: v for k, v in fact.items() if k not in ("evidence_id", "fact_id", "output_sha256")} for fact in facts]


def check_archive_extension(before, current):
    """A follow-up pass may add facts, never replace retrievals or change their rows."""
    old, new = (r.get("operation_facts", []) for r in (before, current))
    require(len(old) <= len(new) <= 8 and primary(old) == primary(new[:len(old)]), "Changed operation prefix")
    if len(new) == len(old):
        return
    trail = before.get("archive_link", {}).get("roles")
    require(trail and trail == current.get("archive_link", {}).get("roles"), "Changed archive trail")
    roles = {item["role"]: item["line"] for item in trail}
    sites = {("mime_attach", roles["attach"]), ("mime_serialize", roles["serialize"])}
    available = {row["line"] for row in before["lines"]}
    for fact in new[len(old):]:
        site = fact["operation"], fact["ranges"][-1]["line"]
        require(site in sites and all(n in available for span in fact["ranges"]
                                      for n in range(span["line"], span["end_line"] + 1)), "Unbound MIME call")
        sites.remove(site)


def paired(directory, case, *, archive=False):
    row, original = sources(case, archive=archive)
    data = load_events(directory / "retrieval/events.jsonl")
    require(data[0]["config_sha256"] == digest(CONFIG), "Different collection config")
    require(data[-1]["event"] == "retrieval_complete", "Incomplete collection")
    found = iter(e for e in data if e.get("case") == case)

    def exchange(branch, step, name, args):
        event = next(found)
        require((event["step"], event["tool"], event["arguments"]) == (step, name, args), "Query change")
        return event["result"]

    view = ModelEvidenceView()
    updated, counts = [], []
    failures = 0
    for step, name, before, current in steps(case, row, original, exchange):
        failures += current["status"] != "ok"
        if name == "search_evidence":
            for key in ("lines", "search_groups", "context_links", "total_lines", "retrieval_model_sha256"):
                require(current.get(key) == before.get(key), f"{case} {step}: changed {key}")
            old, new = (obs.get("operation_facts", []) for obs in (before, current))
            if archive:
                check_archive_extension(before, current)
            else:
                require(primary(new[:4]) == primary(old) and len(new) <= 8, f"Different primary facts {case} {step}")
            counts.append([len(old), len(new)])
        clean, _ = guard_observation(current)
        updated.append({"event": "action_dispatched", "step": step, "action": name})
        updated.append({"event": "observation", "step": step, "model_visible": view.observation(clean)})
    require(next(found, None) is None, "Extra tool response")
    prior, after = reconstruct(original), reconstruct(updated)
    old, _ = catalog(prior, row["sha256"])
    new, _ = catalog(after, row["sha256"])

    def signature(entry):
        return (entry["operation"], entry["tool"], entry["text"],
                tuple((r["line"], r["end_line"], r["quote"]) for r in entry["evidence"]))

    previous = {signature(entry) for entry in old}
    require(previous <= {signature(entry) for entry in new}, "Lost or changed assertion")
    extra = [entry for entry in new if signature(entry) not in previous]
    stats = {"source_run": row["run"], "source_journal_sha256": row["journal_sha256"],
             "vm_calls": len(updated) // 2, "tool_errors": failures, "searches": len(counts),
             "per_search": counts, "eligible_before": len(old), "eligible_after": len(new)}
    return row, after, extra, stats


def run_review(directory, attempt, *, archive=False):
    cfg = read(CONFIG)
    model = OllamaClient(cfg)
    identity = model.inspect()
    cases = {case: paired(directory, case, archive=archive) for case in CASES}
    require(all(row["model"] == identity["digest"] for row, *_ in cases.values()), "Model change")
    journal = Journal(directory / f"review-{attempt}")
    journal.append("review_started", model=identity["digest"], tag=identity["tag"],
                   config_sha256=digest(CONFIG), retrieval_sha256=digest(directory / "retrieval/events.jsonl"))
    call = 0

    def invoke(messages, schema, phase, request_evidence):
        nonlocal call
        free = available_memory_bytes()
        started = time.monotonic()
        if free is not None and free < 256 * 1024**2:
            journal.append("memory_pause", free=free, step=call + 1)
            model.unload()
            while time.monotonic() - started < 45:
                time.sleep(2)
                free = available_memory_bytes()
                if free is not None and free >= 256 * 1024**2:
                    break
        require(free is not None and free >= 256 * 1024**2, "Memory floor")
        call += 1
        record_model_request(journal, step=call, phase=phase, messages=messages, schema=schema,
                             evidence=request_evidence)
        response, usage = model.chat(messages, schema)
        journal.append("model_response", step=call, phase=phase, response=response, metrics=usage,
                       free_ram_before=free, vram_after=model.vram_bytes())
        require(usage["done"] and usage["served_model"] == identity["tag"], "Incomplete or wrong response")
        print(case, call, phase, usage["latency_s"], flush=True)
        return response

    try:
        for case, (row, evidence, _, _) in cases.items():
            entries, _ = catalog(evidence, row["sha256"])
            journal.append("case_started", case=case, source_run=row["run"])
            claims, accepted, rejected = [], [], []
            selected = review_entries(entries, invoke, journal, claims, accepted)
            review(evidence, row["sha256"], invoke, journal, claims, accepted, rejected)
            journal.append("case_done", case=case, accepted=len(accepted), rejected=len(rejected))
            print(case, len(selected), "selected operations", len(accepted), "accepted total", flush=True)
        journal.append("review_complete")
        verify_journal(journal.path)
    finally:
        model.unload()


PUBLIC = ROOT / "deliverables/real-demo-evidence/operation-window-20261220.json"


def gap_coverage(case, evidence, accepted, *, archive=False):
    """Row coverage of a single assertion, independent of its semantic grade."""
    row, original = sources(case, archive=archive)
    profile = read(PROFILES[case])
    prior_review = read(FIELD_REVIEW if archive else REVIEW)["cases"][case]
    require(prior_review["run"] == row["run"] and prior_review["profile_sha256"] == digest(PROFILES[case]),
            "Different baseline")
    old_eid = source_id(profile, original)
    old_record = reconstruct(original)[old_eid]
    new_eid, = [eid for eid, record in evidence.items() if record["tool"] == old_record["tool"]]
    new_record = evidence[new_eid]
    historical = None
    if case == "python":
        historical = {}
        for run in ("20261127T211223_9602dfdd", "20261127T230331_8bd30a1f"):
            historical.update(reconstruct(events(run)))
    reviewed = {e["claim_id"] for e in original
                if e["event"] in ("operation_review_decision", "flow_review_decision") and e.get("claim_id")}
    kept = [c for c in original[-1]["result"]["analysis"]["claims"] if c["id"] in reviewed]

    def windows(claims, eid):
        return [{n for r in c["evidence"] if r["evidence_id"] == eid
                 for n in range(r["line"], r["end_line"] + 1)} for c in claims]

    before, after = windows(kept, old_eid), windows(accepted, new_eid)
    gaps = {key for group in prior_review["gaps"].values() for key in group}
    result = []
    for unit in profile["units"]:
        if unit["id"] not in gaps:
            continue
        lines = required_rows(unit, new_record, profile, historical)
        for n in lines & new_record["line_map"].keys():
            require(old_record["line_map"].get(n) == new_record["line_map"][n]
                    and old_record["line_metadata"].get(n) == new_record["line_metadata"][n],
                    "Moved source coordinate")
        if any(lines <= w for w in after) or any(lines <= w for w in before):
            result.append({"unit": unit["id"], "lines": sorted(lines),
                           "before": any(lines <= w for w in before), "after": any(lines <= w for w in after)})
    return result


def verify_review(directory, attempt, *, archive=False):
    """Rebuild every projected request and check selections against the recorded replies."""
    retrieval = directory / "retrieval/events.jsonl"
    path = directory / f"review-{attempt}/events.jsonl"
    records = load_events(path)
    first = records[0]
    require(first["event"] == "review_started" and records[-1]["event"] == "review_complete"
            and first["retrieval_sha256"] == digest(retrieval)
            and first["config_sha256"] == digest(CONFIG), "Incomplete or mismatched review")
    manifest = load_events(retrieval)[0]
    health = manifest["health"]
    checks = health["isolation"]["checks"]
    require(health["environment"] == "vm" and all(checks[k] is True for k in (
        "vm_hardware", "no_default_gateway", "operator_attestations")), "Unverified VM")
    stream = iter(e for e in records[1:-1] if e["event"] != "memory_pause")
    result = {}
    responses = []

    class Audit:
        def append(self, event, **fields):
            actual = next(stream)
            require(actual["event"] == event and all(actual[k] == v for k, v in fields.items()),
                    f"Unexpected {event} decision")

    audit = Audit()

    def invoke(messages, schema, phase, request_evidence):
        step = len(responses) + 1
        record_model_request(audit, step=step, phase=phase, messages=messages, schema=schema,
                             evidence=request_evidence)
        answer = next(stream)
        usage = answer["metrics"]
        require(answer["event"] == "model_response" and answer["step"] == step and answer["phase"] == phase
                and usage["done"] and usage["served_model"] == first["tag"]
                and answer["free_ram_before"] >= 256 * 1024**2
                and json.loads(usage["raw_response"]) == answer["response"], "Response mismatch")
        responses.append(answer)
        return answer["response"]

    comparison = {}
    for case in CASES:
        row, evidence, extra, stats = paired(directory, case, archive=archive)
        if archive and case == "python":
            from eval.archive_operations import compare
            _, original = sources(case, archive=True)
            comparison["archive_check"] = compare(
                original, evidence, extra, row["sha256"], manifest["source"]
            )
        require(row["model"] == first["model"], "Model mismatch")
        audit.append("case_started", case=case, source_run=row["run"])
        entries, _ = catalog(evidence, row["sha256"])
        claims, accepted, rejected = [], [], []
        offset = len(responses)
        selected = review_entries(entries, invoke, audit, claims, accepted)
        first_flow = len(claims)
        review(evidence, row["sha256"], invoke, audit, claims, accepted, rejected)
        audit.append("case_done", case=case, accepted=len(accepted), rejected=len(rejected))
        added = [{"operation": e["operation"], "line": e["evidence"][-1]["line"],
                  "selected": e["fact_id"] in selected} for e in extra]
        kept_ids = {c["id"] for c in accepted}
        flow = [{"ranges": [[r["line"], r["end_line"]] for r in c["evidence"]],
                 "selected": c["id"] in kept_ids} for c in claims[first_flow:]]
        result[case] = {**stats, "selected": len(selected), "added": added, "flow": flow,
                        "covered_gaps": gap_coverage(case, evidence, accepted, archive=archive),
                        "model_calls": len(responses) - offset}
    require(next(stream, None) is None, "Unaccounted event")
    votes = [e["route"] for e in records if e["event"] == "flow_review_decision"]
    for item, route in zip((f for branch in result.values() for f in branch["flow"]), votes, strict=True):
        item["route"] = route
    return {
        **comparison,
        "scope": "fixed-search-and-review-only", "full_agent_run": False,
        "model": first["tag"], "model_digest": first["model"], "config_sha256": first["config_sha256"],
        "retrieval_sha256": digest(retrieval), "review_sha256": digest(path),
        "study": directory.name, "attempt": attempt, "cases": result,
        "metrics": {
            "model_calls": len(responses),
            "inference_s": round(sum(r["metrics"]["latency_s"] for r in responses), 3),
            "min_free_before_bytes": min(r["free_ram_before"] for r in responses),
            "max_observed_vram_bytes": max((r["vram_after"] for r in responses if r["vram_after"]), default=None),
            "prompt_tokens": sum(r["metrics"]["prompt_tokens"] for r in responses),
            "completion_tokens": sum(r["metrics"]["completion_tokens"] for r in responses),
            "memory_pauses": sum(e["event"] == "memory_pause" for e in records),
        },
    }


def check_public(data, *, archive=False):
    """Check public counts and frozen source references without needing the private VM."""
    require(re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", data["study"]) and type(data["attempt"]) is int
            and data["attempt"] > 0, "Invalid study or attempt")
    require(data["scope"] == "fixed-search-and-review-only" and data["full_agent_run"] is False
            and set(data["cases"]) == set(CASES), "Wrong study scope")
    for key in ("retrieval_sha256", "review_sha256", "config_sha256"):
        require(re.fullmatch("[0-9a-f]{64}", data[key]), "Missing provenance")
    for case, old in zip(CASES, read(FIELD_BATCH if archive else BATCH)["attempts"][1:], strict=True):
        result = data["cases"][case]
        require(result["source_run"] == old["run"] and result["source_journal_sha256"] == old["journal_sha256"]
                and old["model"] == data["model_digest"], "Wrong cohort")
        require(result["vm_calls"] == old["metrics"]["tool_calls"]
                and result["tool_errors"] == old["metrics"]["tool_errors"]
                and result["searches"] == old["calls"]["search_evidence"] == len(result["per_search"]),
                "Missing VM response")
        for a, b in result["per_search"]:
            if archive:
                require(0 <= a <= b <= 8 and b - a <= (2 if case == "python" else 0), "Invalid MIME expansion")
            else:
                require(0 <= a <= 4 and a <= b <= 8 and (a == 4 or a == b), "Invalid expansion")
        additions = {(item["operation"], item["line"]) for item in result["added"]}
        require(len(additions) == len(result["added"]) and len(additions) <= sum(
            b - a for a, b in result["per_search"]), "Duplicate or unaccounted addition")
        require(result["eligible_before"] + len(result["added"]) == result["eligible_after"]
                and sum(x["selected"] for x in result["added"]) <= result["selected"] <= result["eligible_after"],
                "Inconsistent selection")
        gaps = {key for g in read(FIELD_REVIEW if archive else REVIEW)["cases"][case]["gaps"].values() for key in g}
        units = {u["id"]: u for u in read(PROFILES[case])["units"]}
        seen = set()
        for item in result["covered_gaps"]:
            key = item["unit"]
            require(key in gaps and key not in seen and (item["before"] or item["after"]), "Invalid gap")
            seen.add(key)
            expected = {n for r in units[key]["source_references"] for n in range(r["line"], r["end_line"] + 1)}
            require(sorted(expected) == item["lines"], "Different reference rows")
    require(data["metrics"]["model_calls"] == sum(r["model_calls"] for r in data["cases"].values()),
            "Missing model response")
    if archive:
        from eval.archive_operations import validate
        validate(data, read(FIELD_REVIEW), read(PROFILES["python"]))
    return data


FIELD_PUBLIC = PUBLIC.with_name("field-argument-20261220.json")
ARCHIVE_PUBLIC = PUBLIC.with_name("archive-operations-20261220.json")


def projected_claims(entries):
    return [(e["operation"], e["text"], [(r["line"], r["end_line"], r["quote"]) for r in e["evidence"]])
            for e in entries if e["operation"] != "field_call_argument"]


def field_proofs(entries, sample_sha256):
    """Link only the same source lines across the two real .NET investigations."""
    from eval.web_v5_review import WRITER_BATCH

    target = next(r for r in read(WRITER_BATCH)["attempts"] if r["sha256"] == sample_sha256)
    run = target["run"]
    require(digest(ROOT / "runs" / run / "events.jsonl") == target["journal_sha256"], "Changed writer journal")
    log = events(run)
    source = reconstruct(log)[source_id(read(PROFILES["gomorrah"]), log)]
    require(source["sample_sha256"] == sample_sha256, "Different .NET sample")
    links = []
    for entry in entries:
        if entry["operation"] != "field_call_argument":
            continue
        refs = entry["evidence"]
        require(all(r["line"] == r["end_line"] and r["quote"] == source["line_map"].get(r["line"])
                    for r in refs), "Argument citation differs from the full investigation")
        links.append([r["line"] for r in refs])
    return {"run": run, "journal_sha256": target["journal_sha256"], "lines": links}


def field_comparison(directory, attempt):
    """Verify both retrievals and all recorded model attempts for this fixed-query experiment."""
    data = verify_review(directory, attempt)
    initial = STUDY / "field-argument-20261220"
    before = {}
    for case in CASES:
        _, old, _, stats = paired(initial, case)
        row, new, _, _ = paired(directory, case)
        old_entries, _ = catalog(old, row["sha256"])
        new_entries, _ = catalog(new, row["sha256"])

        require(projected_claims(old_entries) == projected_claims(new_entries), "Changed original assertions")
        if case == "gomorrah":
            data["field_proofs"] = field_proofs(new_entries, row["sha256"])
        require(all(e["operation"] != "field_call_argument" for e in old_entries), "Unexpected initial link")
        before[case] = stats["eligible_after"]
    data["initial_retrieval"] = {"study": initial.name, "sha256": digest(initial / "retrieval/events.jsonl"),
                                 "counts": before}
    data["earlier_reviews"] = []
    for number in range(1, attempt):
        path = directory / f"review-{number}/events.jsonl"
        entries = load_events(path)
        require(entries[0]["retrieval_sha256"] == data["retrieval_sha256"]
                and entries[0]["model"] == data["model_digest"]
                and entries[0]["config_sha256"] == data["config_sha256"]
                and entries[-1]["event"] != "review_complete", "Unexpected prior attempt")
        data["earlier_reviews"].append({"attempt": number, "sha256": digest(path),
                                        "responses": sum(e["event"] == "model_response" for e in entries),
                                        "last_event": entries[-1]["event"]})
    return check_field_comparison(data)


def check_field_comparison(data):
    check_public(data)
    original = check_public(read(PUBLIC))
    require(all(original[k] == data[k] for k in ("model_digest", "config_sha256")), "Different baseline")
    before = data["initial_retrieval"]
    prior = data["earlier_reviews"]
    require(re.fullmatch("[0-9a-f]{64}", before["sha256"]) and before["sha256"] != data["retrieval_sha256"]
            and len(prior) == data["attempt"] - 1 and len({r["sha256"] for r in prior}) == len(prior)
            and all(r["attempt"] == i and re.fullmatch("[0-9a-f]{64}", r["sha256"])
                    and r["responses"] == 0 and r["last_event"] == "model_request"
                    for i, r in enumerate(prior, 1)), "Missing earlier attempts")

    def sites(items):
        return {(f["operation"], f["line"]) for f in items}

    for case in CASES:
        row, base = data["cases"][case], original["cases"][case]
        links = [f for f in row["added"] if f["operation"] == "field_call_argument"]
        require(before["counts"][case] == base["eligible_after"]
                and row["eligible_after"] == base["eligible_after"] + len(links)
                and sites(row["added"]) - sites(links) == sites(base["added"])
                and all(type(f["selected"]) is bool for f in links), "Changed field comparison")
    validate_field_sites(data)
    return data


def validate_field_sites(data):
    """Match the source coordinates to dropped ideas, independently of model votes."""
    from eval.web_v5_review import WRITER_BATCH, WRITER_REVIEW

    proof = data["field_proofs"]
    target = read(WRITER_BATCH)["attempts"][-1]
    case = read(WRITER_REVIEW)["cases"]["gomorrah"]
    require(proof["run"] == target["run"] == case["run"]
            and target["sha256"] == read(PROFILES["gomorrah"])["sample_sha256"]
            and proof["journal_sha256"] == target["journal_sha256"], "Different .NET control")
    row = data["cases"]["gomorrah"]
    votes = {e["line"]: e["selected"] for e in row["added"] if e["operation"] == "field_call_argument"}
    require(len(proof["lines"]) == len(votes) and all(
        len(lines) == 4 and all(type(n) is int and n > 0 for n in lines) and sorted(set(lines)) == lines
        for lines in proof["lines"]) and {lines[-1] for lines in proof["lines"]} == set(votes),
        "Different argument sites")
    matched = []
    units = {u["id"]: u for u in read(PROFILES["gomorrah"])["units"]}
    for key in case["gaps"]["lost_at_review"]:
        old, = [c for c in case["claims"] if not c["kept"] and key in c["units"]]
        expected = [r["line"] for r in units[key]["source_references"]]
        matches = [numbers for numbers in proof["lines"] if numbers[-2:] == expected]
        require(len(matches) == 1, "Different argument sites")
        lines = matches[0]
        covered = any(gap["unit"] == key and gap["after"] for gap in row["covered_gaps"])
        require(covered == votes[lines[-1]], "Argument vote differs from covered lines")
        require(all(any(lo <= n <= hi for lo, hi in old["spans"]) for n in lines)
                and lines[:2] == [lo for lo, hi in old["spans"] if lo == hi],
                "Different original claim citations")
        matched.append({"unit": key, "claim": old["id"], "lines": lines, "selected": votes[lines[-1]]})
    require(len(matched) == len(votes), "Unaccounted argument site")
    return matched


def field_results():
    study = check_field_comparison(read(FIELD_PUBLIC))
    return {
        "run": study["field_proofs"]["run"],
        "before": sum(study["initial_retrieval"]["counts"].values()),
        "after": sum(row["eligible_after"] for row in study["cases"].values()),
        "searches": sum(row["searches"] for row in study["cases"].values()),
        "prior_attempts": len(study["earlier_reviews"]),
        "calls": study["metrics"]["model_calls"],
        "sites": validate_field_sites(study),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("collect", "review", "report", "verify", "public"))
    parser.add_argument("--study")
    parser.add_argument("--attempt", type=int)
    experiment = parser.add_mutually_exclusive_group()
    experiment.add_argument("--field-use", action="store_true", help="Check the additional .NET call arguments")
    experiment.add_argument("--archive", action="store_true", help="Recheck MIME calls on the 20 December searches")
    args = parser.parse_args()
    receipt = PUBLIC
    if args.field_use:
        receipt = FIELD_PUBLIC
    elif args.archive:
        receipt = ARCHIVE_PUBLIC
    if args.stage == "public":
        result = check_field_comparison(read(receipt)) if args.field_use else check_public(read(receipt), archive=args.archive)
    else:
        published = read(receipt) if args.stage == "verify" else {}
        study = args.study or published.get("study")
        attempt = args.attempt or published.get("attempt", 1)
        if not study or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", study) or attempt < 1:
            parser.error("Specify --study and a positive attempt")
        directory = STUDY / study
        if args.stage == "collect":
            return collect(directory, archive=args.archive)
        if args.stage == "review":
            return run_review(directory, attempt, archive=args.archive)
        if args.field_use:
            result = field_comparison(directory, attempt)
        else:
            result = verify_review(directory, attempt, archive=args.archive)
            check_public(result, archive=args.archive)
        if args.stage == "verify":
            require(result == published, "Different receipt")
        else:
            dump_json(directory / f"review-{attempt}/summary.json", result)
    print(json.dumps({case: {k: row[k] for k in ("eligible_before", "eligible_after", "selected")}
                      for case, row in result["cases"].items()}))


if __name__ == "__main__":
    main()
