"""Verify one complete cohort at a time without exporting source text."""
import argparse
from collections import Counter
from hashlib import sha256
import json

from eval import gomorrah_scope
from eval.score_public_batch import metrics
from eval.transfer_live_audit import signature
from eval.web_integration import PLAN, summary
from eval.web_report_exposure import events, source_id
from eval.web_report_quality import EVIDENCE, PROFILE, ROOT, dotnet_profiles, read
from eval.vm_input_runs import require
from lab_web.cases import records_for

BATCH = EVIDENCE / "web-component-v5-20261214.json"
REVIEW = EVIDENCE / "web-component-v5-review.json"
WRITER_BATCH = EVIDENCE / "web-writer-20261220.json"
WRITER_REVIEW = EVIDENCE / "web-writer-review.json"
FIELD_BATCH = EVIDENCE / "web-field-20261220.json"
FIELD_REVIEW = EVIDENCE / "web-field-review.json"
PROFILES = {"aspnet": None, "python": PROFILE, "gomorrah": dotnet_profiles()["gomorrah"][1]}
LABELS = ("correct", "incorrect", "unsupported")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def proposals(run, journal_hash, profile):
    folder = ROOT / "runs" / run
    log = events(run)
    require(digest(folder / "events.jsonl") == journal_hash, "Journal differs from receipt")
    report = read(folder / "report.private.json")
    require(log[-1]["event"] == "run_finished" and log[-1]["result"] == report, "Different final report")
    saved = read(folder / "report.model-raw.json")["claims"]
    kept = {c["id"]: c for c in report["analysis"]["claims"]}
    dropped = {r["claim"]["id"]: r["claim"] for r in report["analysis"]["rejected_claims"]}
    require(not kept.keys() & dropped.keys() and len(saved) == len(kept) + len(dropped)
            and {c["id"]: c for c in saved} == (kept | dropped), "Unaccounted proposal")
    records = records_for(run)
    if profile:
        eid = source_id(profile, log)
    else:
        eid, = {r["evidence_id"] for c in saved for r in c["evidence"]}
        require(records[eid]["tool"] == "decompile_dotnet", "Expected ILSpy evidence")
    require(records[eid]["sample_sha256"] == report["sample_sha256"], "Wrong source")
    for claim in saved:
        yield {"id": claim["id"], "kind": claim["kind"], "kept": claim["id"] in kept,
               "signature": signature(claim, records, eid),
               "spans": [[r["line"], r["end_line"]] for r in claim["evidence"]]}


def previous_grades(name, path):
    """Only identical assertions, typed values, source windows and text can inherit a review."""
    if not path:
        return {}
    profile = read(path)
    grades = {}
    if name == "gomorrah":
        prior = read(gomorrah_scope.PUBLIC)
        gomorrah_scope.published(prior)
        for case in prior["cases"]:
            for row in case["claims"]:
                grades.setdefault(row["signature"], []).append(row["atoms"])
        runs = [dotnet_profiles()[name][0]]
        directory = "web-dotnet-quality"
    else:
        runs = read(EVIDENCE / "web-stability-python.json")["runs"]
        directory = "web-python-quality"
    for run in runs:
        mapping = read(EVIDENCE / directory / run / "atomic-mapping.json")
        require(mapping["profile_sha256"] == digest(path)
                and mapping["raw_report_sha256"] == digest(ROOT / "runs" / run / "report.model-raw.json"),
                "Different donor or reference")
        atoms = {c["claim_id"]: [[a["unit_key"], a["label"]] for a in c["atoms"]] for c in mapping["claims"]}
        for row in proposals(run, read(EVIDENCE / f"web-{run}.json")["journal_sha256"], profile):
            grades.setdefault(row["signature"], []).append(atoms[row["id"]])
    return {key: values[0] for key, values in grades.items()
            if values[0] and all(v == values[0] for v in values)}


def inherited(atoms, units):
    require(all(label in LABELS for _, label in atoms), "Unknown prior label")
    return {"label": max((label for _, label in atoms), key=LABELS.index),
            "units": sorted({key for key, label in atoms if label == "correct" and key in units}),
            "errors": sorted({key for key, label in atoms if label != "correct"}),
            "origin": "identical_signature"}


def component_grades(name, review_file=REVIEW):
    """Index unambiguous decisions from one verified cohort by exact signature."""
    case = read(review_file)["cases"][name]
    profile = PROFILES[name]
    require(case["profile_sha256"] == (digest(profile) if profile else None), "Different reference profile")
    grades = {}
    for row in case["claims"]:
        assessment = {k: row[k] for k in ("kind", "label", "units", "errors", "spans")}
        if grades.setdefault(row["signature"], assessment) != assessment:
            grades[row["signature"]] = None
    return {key: value for key, value in grades.items() if value is not None}


def check_case(name, case, receipt, private, *, component=None, writer=None):
    path = PROFILES[name]
    profile = read(path) if path else None
    units = {u["id"]: u for u in profile["units"]} if profile else {}
    require(case["run"] == receipt["run"] and case["profile_sha256"] == (digest(path) if path else None)
            and (not profile or profile["sample_sha256"] == receipt["sha256"]), "Review identity mismatch")
    rows = case["claims"]
    require(len(rows) == len({r["id"] for r in rows}) == receipt["claims"] + receipt["rejected"]
            and sum(r["kept"] is True for r in rows) == receipt["claims"], "Missing/duplicated proposals")
    if private:
        original = list(proposals(case["run"], receipt["journal_sha256"], profile))
        donors = previous_grades(name, path)
    for index, row in enumerate(rows):
        require(row["id"] == f"C{index + 1}" and all(c in "0123456789abcdef" for c in row["signature"]),
                "Invalid claim position or signature")
        require(row["label"] in LABELS and type(row["kept"]) is bool and row["origin"] in
                {"identical_signature", "technical_review", "component_v5", "writer"}, "Invalid review decision")
        signature_key = row["signature"]
        older = component.get(signature_key) if component else None
        newer = writer.get(signature_key) if writer else None
        require(not older or not newer or older == newer, "Conflicting prior decisions")
        prior = newer or older
        if prior:
            expected = "writer" if newer else "component_v5"
            require(row["origin"] == expected, "Matching decision must be retained")
            require(all(row[k] == v for k, v in prior.items()), "Different component review")
        else:
            require(row["origin"] not in ("component_v5", "writer"), "No matching prior decision")
        require(len(set(row["units"])) == len(row["units"]) and all(
            key in units and units[key]["kind"] == row["kind"] for key in row["units"]), "Wrong kind or reference")
        require((row["label"] == "correct") == (row["errors"] == [])
                and all(isinstance(key, str) and key and key not in units for key in row["errors"]),
                "Missing or invalid error key")
        require(all(type(a) is int and type(b) is int and 1 <= a <= b for a, b in row["spans"])
                and row["spans"] and len(row["signature"]) == 64, "Missing or inconsistent citation")
        if row["origin"] == "technical_review":
            require(row.get("reason", "").strip(), "Missing assessment")
        if private:
            require(all(row[k] == value for k, value in original[index].items()), "Different text or citation")
            if row["origin"] in ("component_v5", "writer"):
                continue
            prior = donors.get(row["signature"])
            if prior:
                require(all(row[k] == v for k, v in inherited(prior, units).items()), "Changed prior grade")
            else:
                require(row["origin"] == "technical_review", "No matching donor")
    return units


def score(rows, units):
    counts = Counter(r["label"] for r in rows)
    matched = {unit for row in rows for unit in row["units"]}
    result = {"claims": {label: counts[label] for label in LABELS}, "total": len(rows),
              "unsupported_rate": counts["unsupported"] / len(rows) if rows else None}
    if units:
        result["matched"] = sorted(matched)
        result["missed"] = sorted(units.keys() - matched)
        errors = {}
        for row in rows:
            for key in row["errors"]:
                require(errors.setdefault(key, row["label"]) == row["label"], "Inconsistent error label")
        mistakes = Counter(errors.values())
        result["atomic"] = metrics({"correct": len(matched), "missed": len(units) - len(matched),
                                    "incorrect": mistakes["incorrect"], "unsupported": mistakes["unsupported"]})
    return result


def gap_groups(name, case, scores):
    from eval.web_report_exposure import reconstruct, request_windows, required_rows

    historical = None
    if name == "python":
        historical = {}
        for run in ("20261127T211223_9602dfdd", "20261127T230331_8bd30a1f"):
            historical.update(reconstruct(events(run)))
    profile = read(PROFILES[name])
    journal = events(case["run"])
    eid = source_id(profile, journal)
    source = reconstruct(journal)[eid]
    windows = request_windows(journal, eid, source["line_map"], include_flow=True)
    visible = set().union(*windows)
    groups = {}
    for unit in profile["units"]:
        key = unit["id"]
        if key not in scores["final"]["missed"]:
            continue
        required = required_rows(unit, source, profile, historical)
        if key in scores["raw"]["matched"]:
            group = "lost_at_review"
        elif required - source["line_map"].keys():
            group = "missing_from_retrieval"
        elif any(required <= window for window in windows):
            group = "in_one_request"
        elif required <= visible:
            group = "split_across_requests"
        else:
            group = "retrieved_but_not_in_requests"
        groups.setdefault(group, []).append(key)
    return groups


def evaluate(data, *, private=False, batch_file=BATCH):
    """Report sentence quality and unique reference coverage with distinct denominators."""
    batch = summary(read(batch_file), plan_file=PLAN.with_name(batch_file.name))
    require(batch_file in (BATCH, WRITER_BATCH, FIELD_BATCH), "Unknown review cohort")
    use_writer = batch_file == FIELD_BATCH
    if batch_file != BATCH:
        donor = WRITER_BATCH if use_writer else BATCH
        donor_review = WRITER_REVIEW if use_writer else REVIEW
        binding = "writer_review_sha256" if use_writer else "component_review_sha256"
        require(data[binding] == digest(donor_review), "Different donor cohort")
        checked_review(private=private, writer=use_writer)
        for old, new in zip(read(donor)["attempts"], batch["attempts"], strict=True):
            require(old["run"] < new["run"], "Donor must precede reviewed run")
            require(all(old[k] == new[k] for k in ("sha256", "model", "config_sha256")),
                    "Different input, model or investigation settings")
    require(batch["same_build"] and data["batch_sha256"] == digest(batch_file)
            and set(data["cases"]) == set(PROFILES), "Wrong web cohort")
    require(data["scope"] == "development_technical_review" and data["human_reviewers"] == 0,
            "Review provenance must be retained")
    result = {}
    for name, receipt in zip(PROFILES, batch["attempts"], strict=True):
        case = data["cases"][name]
        units = check_case(name, case, receipt, private,
                           component=component_grades(name) if batch_file != BATCH else None,
                           writer=component_grades(name, WRITER_REVIEW) if use_writer else None)
        rows = case["claims"]
        result[name] = {"raw": score(rows, units), "final": score([r for r in rows if r["kept"]], units)}
        if not units:
            continue
        groups = case["gaps"]
        missing = sorted(key for ids in groups.values() for key in ids)
        require(missing == result[name]["final"]["missed"], "Gap list differs from missed units")
        lost = set(result[name]["raw"]["matched"]) - set(result[name]["final"]["matched"])
        require(set(groups.get("lost_at_review", [])) == lost, "Wrong loss count")
        if private:
            require(groups == gap_groups(name, case, result[name]), "Gap categories differ from model requests")
    for stage in ("raw", "final"):
        rows = [r for case in data["cases"].values() for r in case["claims"] if stage == "raw" or r["kept"]]
        totals = score(rows, {})
        totals["atomic"] = metrics({
            key: sum(result[name][stage]["atomic"][key] for name in ("python", "gomorrah"))
            for key in (*LABELS, "missed")
        })
        totals["inherited"] = sum(r["origin"] != "technical_review" for r in rows)
        result[stage] = totals
    return result


def reference_breakdown(review):
    """Count each graded idea once within its sample and preserve all reference kinds."""
    counts = {}
    for name, path in PROFILES.items():
        if not path:
            continue
        units = {u["id"]: u for u in read(path)["units"]}
        rows = [row for row in review["cases"][name]["claims"] if row["kept"]]
        for kind in sorted({u["kind"] for u in units.values()}):
            group = {key: u for key, u in units.items() if u["kind"] == kind}
            selected = [row for row in rows if row["kind"] == kind]
            measured = score(selected, group)["atomic"]
            totals = counts.setdefault(kind, Counter())
            for field in (*LABELS, "missed"):
                totals[field] += measured[field]
    overall = review["scores"]["final"]["atomic"]
    for field in (*LABELS, "missed"):
        require(sum(group[field] for group in counts.values()) == overall[field],
                "Per-kind counts differ from the final assessment")
    return {kind: metrics(group) for kind, group in counts.items()}


def verify_arguments(review, private):
    case = review["cases"]["gomorrah"]
    results = review["argument_recheck"]
    expected = {key for key in case["gaps"]["lost_at_review"] if key.endswith("-decrypt-call")}
    claims = [row for row in case["claims"] if not row["kept"] and row["label"] == "correct"
              and expected.intersection(row["units"])]
    require(expected and {k for row in claims for k in row["units"] if k in expected} == expected
            and results == [{"id": row["id"], "signature": row["signature"]} for row in claims],
            "Argument replay differs from rejected source claims")
    batch = read(FIELD_BATCH)
    replay = review["report_replay"]
    require(set(replay) == set(PROFILES), "Missing replay case")
    for name, receipt in zip(PROFILES, batch["attempts"], strict=True):
        added = [r["id"] for r in results] if name == "gomorrah" else []
        require(replay[name] == {
            "responses": receipt["metrics"]["model_calls"] - receipt["react_steps"],
            "retained": receipt["claims"] + len(added),
            "argument_context": added,
            "verdict": receipt["verdict"],
        }, "Report replay differs from original cohort")
    if private:
        from eval.web_report_replay import replay_reports
        require(replay_reports(review) == replay, "Different replay result")


def checked_review(*, private=False, writer=False, field=False):
    require(not (field and writer), "Select one review cohort")
    batch, path = BATCH, REVIEW
    if writer:
        batch, path = WRITER_BATCH, WRITER_REVIEW
    elif field:
        batch, path = FIELD_BATCH, FIELD_REVIEW
    review = read(path)
    scores = evaluate(review, private=private, batch_file=batch)
    require(scores == review["scores"], "Published results differ from individual decisions")
    if field:
        verify_arguments(review, private)
    return review


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-private", action="store_true")
    cohort = parser.add_mutually_exclusive_group()
    cohort.add_argument("--field", action="store_true", help="Verify the full field argument cohort")
    cohort.add_argument("--writer", action="store_true", help="Verify the 20 December writer cohort")
    args = parser.parse_args()
    result = checked_review(private=args.verify_private, writer=args.writer, field=args.field)
    measured = {key: result["scores"][key] for key in ("raw", "final")}
    if args.writer or args.field:
        measured["final_by_kind"] = reference_breakdown(result)
    if args.field:
        measured["report_replay"] = result["report_replay"]
    print(json.dumps(measured, indent=2))
