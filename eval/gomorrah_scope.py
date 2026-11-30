"""Measure the two API sites and score every proposal against one frozen reference."""
import argparse
from collections import Counter
from hashlib import sha256
import json

from eval.named_reader_study import entries, response
from eval.score_public_batch import metrics
from eval.search_target_study import collect as collect_actions, score as score_actions
from eval.transfer_live_audit import check, signature
from eval.web_report_exposure import source_id
from eval.web_report_quality import EVIDENCE, ROOT, read
from eval.vm_input_runs import require
from eval.verdict_reference import expected_verdict
from lab_web.cases import directory, records_for
from stealer_agent.journal import canonical, dump_json

TRIAL = ROOT / "eval/adjudications/gomorrah-scope-trial.json"
MANUAL = TRIAL.with_name("gomorrah-scope-grades.json")
PUBLIC = EVIDENCE / "gomorrah-scope-study.json"
DONOR = "20261128T102315_837894d1"
CHILD = "20261130T130924_4faf105f"
NOTE = "dotnet.dataprotectionscope"


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def checked_donor():
    prior = read(EVIDENCE / f"transfer-live-{DONOR}.json")
    result = check(DONOR, prior["interaction"], include_decisions=True)
    decisions = result.pop("decisions")
    require(result == prior and not result["unmatched"], "Incomplete or changed donor")
    return {d["signature"]: d["atoms"] for d in decisions if d["atoms"]}


def site_requests(log, source, line, tag):
    """Verify the actual messages and replies; a citation alone does not prove model exposure."""
    from stealer_agent.api_reference import reference_prompt
    target = source["line_map"][line]
    require("ProtectedData.Unprotect(" in target and "(DataProtectionScope)0)" in target,
            "Different enum argument or call")
    calls = []
    for i, event in enumerate(log):
        if event["event"] == "card_api_reference":
            pack = event["reference"]
        if event["event"] != "model_request" or event["phase"] not in ("card_generate", "card_review"):
            continue
        if not any(row["line"] == line and row["text"] == target for ref in event["evidence"]
                   if ref["evidence_id"] == source["evidence_id"] for row in ref["lines"]):
            continue
        system, user = event["messages"]
        payload = json.loads(user["content"])
        require(system["role"] == "system" and user["role"] == "user"
                and target.strip() in payload["code"] and system["content"].endswith(reference_prompt(pack)),
                "Prompt does not contain source row or recorded API notes")
        action = response(event, log[i + 1], tag)
        prefix = system["content"].removesuffix(reference_prompt(pack))
        without_enum = {"entries": [r for r in pack["entries"] if r["id"] != NOTE]}
        base_system = prefix + reference_prompt(without_enum)
        calls.append({"phase": event["phase"], "event": event["sequence"], "version": pack["version"],
                      "enum_note": any(x["id"] == NOTE for x in pack["entries"]),
                      "system_without_enum_sha256": sha256(base_system.encode()).hexdigest(),
                      "user_sha256": sha256(canonical(payload)).hexdigest(),
                      "schema_sha256": event["schema_sha256"], "reply_sha256": log[i + 1]["sha256"],
                      "statements": [c["text"] for c in action["claims"]] if event["phase"] == "card_generate" else [],
                      "supported": action.get("supported")})
    return calls


def collect(run, donor, manual, protocol, profile):
    folder = directory(run)
    live = collect_actions(run)
    log = entries(folder / "events.jsonl")
    report = read(folder / "report.private.json")
    raw = read(folder / "report.model-raw.json")["claims"]
    analysis = report["analysis"]
    kept = {c["id"]: c for c in analysis["claims"]}
    rejected = {r["claim"]["id"]: r["claim"] for r in analysis["rejected_claims"]}
    require(not (kept.keys() & rejected.keys()) and len(raw) == len(kept) + len(rejected)
            and {c["id"]: c for c in raw} == (kept | rejected), "Unaccounted proposal")
    records = records_for(run)
    eid = source_id(profile, log)
    source = records[eid]
    seen = []
    for c in raw:
        key = signature(c, records, eid)
        spans = [[r["line"], r["end_line"]] for r in c["evidence"]]
        require((key in donor) != (key in manual), f"Missing or conflicting grade for {run} {c['id']} {key}")
        grade = donor[key] if key in donor else manual[key]["atoms"]
        seen.append({"id": c["id"], "kind": c["kind"], "signature": key, "spans": spans,
                     "kept": c["id"] in kept, "origin": DONOR if key in donor else MANUAL.name,
                     "atoms": [list(atom) for atom in grade]})
    sites = []
    for line in protocol["sites"]:
        calls = site_requests(log, source, line, report["model"]["tag"])
        claims = [{"id": c["id"], "text": c["text"], "kept": c["id"] in kept} for c in raw
                  if any(r["line"] <= line <= r["end_line"] for r in c["evidence"])]
        sites.append({"line": line, "requests": calls, "claims": claims})
    version, = [e for e in log if e["event"] == "source_version"]
    return {"live": live, "raw_sha256": file_hash(folder / "report.model-raw.json"),
            "output_sha256": source["output_sha256"], "claims": seen, "sites": sites}, version["files"]


def stage_score(rows, units):
    grades = {}
    for row in rows:
        for uid, grade in row["atoms"]:
            require(grade in {"correct", "incorrect", "unsupported"} and grades.setdefault(uid, grade) == grade,
                    "Unknown or conflicting atom label")
            if uid in units:
                require(grade == "correct" and row["kind"] == units[uid]["kind"]
                        and all(any(a <= ref["line"] and b >= ref["end_line"] for a, b in row["spans"])
                                for ref in units[uid]["source_references"]), "Unbound reference unit")
    missed = sorted(units.keys() - grades.keys())
    counts = Counter(grades.values())
    return {**metrics({"correct": len(units) - len(missed), "incorrect": counts["incorrect"],
                       "unsupported": counts["unsupported"], "missed": len(missed)}),
            "missed_units": missed, "additional_correct": counts["correct"] - len(units) + len(missed)}


def published(data=None):
    data = read(PUBLIC) if data is None else data
    protocol = read(TRIAL)
    manual = read(MANUAL)
    profile_path = ROOT / protocol["reference_profile"]
    profile = read(profile_path)
    units = {u["id"]: u for u in profile["units"]}
    before, after = data["cases"]
    require(data["protocol_sha256"] == file_hash(TRIAL) and data["manual_sha256"] == file_hash(MANUAL)
            and file_hash(profile_path) == protocol["reference_sha256"] and len(units) == 40
            and not profile["model_self_review_used_as_truth"] and not profile["human_reviewers"]
            and [c["live"]["run"] for c in data["cases"]] == [protocol["parent"], CHILD]
            and before["live"]["journal_sha256"] == protocol["parent_journal"]
            and before["live"]["other_config_sha256"] == after["live"]["other_config_sha256"]
            and list(data["source_changes"]) == ["stealer_agent/api_reference.py"], "Comparison inputs differ")
    out = []
    used = set()
    for case in data["cases"]:
        live = case["live"]
        rows = case["claims"]
        kept = [c for c in rows if c["kept"]]
        require(live["sample_sha256"] == protocol["sample_sha256"] and live["model_digest"] == protocol["model_digest"]
                and live["isolated"] and live["requests"] == live["responses"] and not any(live["exposure"].values())
                and case["output_sha256"] == profile["source_references"][0]["output_sha256"]
                and len(rows) == len({c["id"] for c in rows}) == live["accepted_claims"] + live["rejected_claims"]
                and len(kept) == live["accepted_claims"], "Different sample, parser or claim count")
        for row in rows:
            if row["origin"] == MANUAL.name:
                used.add(row["signature"])
                require(manual[row["signature"]]["atoms"] == row["atoms"], "Different manual grade")
            else:
                require(row["origin"] == DONOR, "Unknown grade source")
        require([s["line"] for s in case["sites"]] == protocol["sites"], "Different sites")
        sites = []
        for site in case["sites"]:
            gen = [r for r in site["requests"] if r["phase"] == "card_generate"]
            reviewed = [r for r in site["requests"] if r["phase"] == "card_review"]
            by_id = {r["id"]: r for r in rows}
            judgments = []
            for claim in site["claims"]:
                row = by_id[claim["id"]]
                require(claim["kept"] == row["kept"] and any(a <= site["line"] <= b for a,b in row["spans"]),
                        "Site claim differs from scored report")
                text = claim["text"]
                grade_keys = dict(row["atoms"])
                incorrect = {"invalid-dpapi-scope-name-4099", "invalid-machine-scope-4890"}
                if any(grade_keys.get(key) == "incorrect" for key in incorrect):
                    scope = "incorrect"
                elif grade_keys.get(f"current-user-{site['line']}") == "correct":
                    scope = "correct"
                else:
                    scope = "unspecified"
                require(any(text in r["statements"] for r in gen), "Unbound statement at reviewed enum site")
                judgments.append({**claim, "scope": scope})
            sites.append({"line": site["line"], "generation": len(gen), "review": len(reviewed),
                          "enum_note": any(r["enum_note"] for r in gen), "claims": judgments})
        out.append({"run": live["run"], "verdict": live["verdict"], "expected_verdict": expected_verdict(ROOT, live["sample_sha256"]),
                    "actions": score_actions(live), "missing_roles": live["missing_verdict_roles"], "calls": live["responses"],
                    "vm": live["observations"], "seconds": live["seconds"], "raw_count": len(rows),
                    "kept_count": len(kept), "raw": stage_score(rows, units),
                    "retained": stage_score(kept, units), "sites": sites})
    require(used == set(manual), "Unused manual grade")
    for left, right in zip(before["sites"], after["sites"], strict=True):
        original, = [r for r in left["requests"] if r["phase"] == "card_generate"]
        updated, = [r for r in right["requests"] if r["phase"] == "card_generate"]
        require(not original["enum_note"] and updated["enum_note"]
                and original["version"] == "static-api-reference/2" and updated["version"] == "static-api-reference/3"
                and all(original[k] == updated[k] for k in ("user_sha256", "schema_sha256", "system_without_enum_sha256")),
                "Generator inputs differ beyond the API reference at a measured site")
    return out


def reconstruct():
    protocol = read(TRIAL)
    profile = read(ROOT / protocol["reference_profile"])
    donor, manual = checked_donor(), read(MANUAL)
    runs = [protocol["parent"], CHILD]
    candidates = sorted(p.name for p in directory(CHILD).parent.iterdir() if runs[0] < p.name <= CHILD
                        and (p / "events.jsonl").is_file())
    # A stricter condition than selecting the first *successful* run of this file.
    require(candidates == [CHILD], "Intervening run requires checking the inclusion rule")
    pairs = [collect(r, donor, manual, protocol, profile) for r in runs]
    old, new = [v for _, v in pairs]
    changes = {k: [old.get(k), new.get(k)] for k in sorted(old.keys() | new.keys()) if old.get(k) != new.get(k)}
    return {"protocol_sha256": file_hash(TRIAL), "manual_sha256": file_hash(MANUAL),
            "source_changes": changes, "cases": [c for c, _ in pairs]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--collect", action="store_true")
    mode.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    if args.collect or args.verify_private:
        observed = reconstruct()
        published(observed)
        if args.collect and not PUBLIC.exists():
            dump_json(PUBLIC, observed)
        require(observed == read(PUBLIC), "Receipt differs from private journals")
    for case in published():
        print(case["run"], case["retained"], case["verdict"])
