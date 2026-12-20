"""Keep the public web evaluation reproducible even on a clone without the lab."""

from copy import deepcopy

import pytest

from eval import web_report_quality as quality


def test_every_web_claim_and_omission_survives_publication():
    cohort = quality.reports()
    assert [len(run["rows"]) for run in cohort] == [30, 30, 39]
    for run in cohort:
        assert len(run["missed"]) == run["after_filter"]["missed"]
        assert run["after_filter"]["cited"] == sum(
            bool(row["lines"]) and row["retained"] for row in run["rows"]
        )
    last = {row["id"]: row for row in cohort[-1]["rows"]}
    assert (last["C16"]["label"], last["C16"]["retained"]) == ("correct", False)
    assert (last["C12"]["label"], last["C12"]["retained"]) == ("incorrect", True)


def test_a_repeated_run_cannot_count_as_three(monkeypatch):
    original = quality.read

    def repeat(path):
        data = original(path)
        if path.name == "web-stability-python.json":
            data = deepcopy(data)
            data["runs"][1] = data["runs"][0]
        return data

    monkeypatch.setattr(quality, "read", repeat)
    with pytest.raises(ValueError, match="distinct terminal runs"):
        quality.reports()


def test_cross_format_batch_counts_samples_once_and_preserves_verdicts():
    group = quality.current_batch()
    runs = {item["run_id"] for item in group["cases"]}
    graded = [
        quality.reports()[0],
        quality.reports(sample="gomorrah")[0],
        quality.reports(sample="mercurial")[0],
    ]
    assert runs == {r["run"] for r in graded}
    assert (group["total_attempts"], group["correct_verdicts"]) == (3, 0)
    for stage in ("raw", "after_filter"):
        summary = group[stage]["declared_units"]
        for name in ("correct", "incorrect", "unsupported", "missed"):
            assert summary[name] == sum(r[stage][name] for r in graded)
        assert summary["correct"] + summary["missed"] == 97


def test_dashboard_preserves_completed_and_correct_as_separate_counts():
    from eval.web_integration import dashboard_batches

    batches = {b["id"]: b for b in dashboard_batches()}
    before = batches["recheck-20261214"]
    after = batches["component-v5-20261214"]
    assert before["same_build"] and after["same_build"]
    assert before["completed"] == after["completed"] == 3
    assert before["correct_verdicts"] == 0
    assert after["correct_verdicts"] == 1
    assert after["cited"] == after["claims"] == 78
    assert len(after["successful_tools"]) == 5
    assert [r["sha256"] for r in before["attempts"]] == [r["sha256"] for r in after["attempts"]]
    assert after["attempts"][0]["verdict"] == "benign"
    assert all(row["missing_roles"] == ["data_link_claim_ids"] for row in after["attempts"][1:])


def test_receipt_rejects_inconsistent_counts_and_successful_tools():
    from eval.web_integration import PUBLIC, read, summary

    original = read(PUBLIC)
    for key, value in [("claims_with_raw_citation", 500), ("distinct_tools", ["unknown_tool"])]:
        modified = deepcopy(original)
        modified["attempts"][0][key] = value
        with pytest.raises(ValueError):
            summary(modified)


def test_component_review_separates_claim_quality_and_reference_coverage():
    from eval.web_v5_review import checked_review, evaluate

    review = checked_review()
    raw = review["scores"]["raw"]
    final = review["scores"]["final"]
    assert (raw["total"], final["total"]) == (83, 78)
    assert raw["inherited"] == 53
    assert final["claims"] == {"correct": 72, "incorrect": 3, "unsupported": 3}
    assert final["atomic"]["correct"] == 39 and final["atomic"]["missed"] == 37
    assert "atomic" not in review["scores"]["aspnet"]["final"]
    assert final["atomic"]["f1"] < raw["atomic"]["f1"]
    missing = deepcopy(review)
    missing["cases"]["python"]["gaps"]["lost_at_review"].clear()
    with pytest.raises(ValueError, match="Gap list"):
        evaluate(missing)
    invalid = deepcopy(review)
    invalid["cases"]["python"]["claims"][0]["units"] = ["PY24-A28"]
    with pytest.raises(ValueError, match="Wrong kind"):
        evaluate(invalid)
    del invalid["cases"]["python"]["claims"][0]
    with pytest.raises(ValueError, match="Missing/duplicated"):
        evaluate(invalid)


def test_reference_duplicates_and_repeated_mistakes_count_once():
    from eval.web_v5_review import score

    rows = [{"label": "incorrect", "units": ["one"], "errors": ["same-error"]}] * 2
    result = score(rows, {"one": {}, "two": {}})
    assert result["claims"]["incorrect"] == 2
    assert result["atomic"]["correct"] == result["atomic"]["incorrect"] == 1
    assert result["atomic"]["missed"] == 1
    assert result["atomic"]["precision"] == result["atomic"]["recall"] == 0.5


def test_writer_batch_preserves_the_failed_control_and_retry():
    from eval.web_integration import PLAN, dashboard_batches, read, summary
    from eval.web_v5_review import WRITER_BATCH

    batch = next(b for b in dashboard_batches() if b["id"] == "writer-20261220")
    assert batch["same_build"] and batch["claims"] == batch["cited"] == 87
    assert batch["first_attempt_correct"] == 0 and batch["correct_verdicts"] == 1
    assert [r["status"] for r in batch["earlier_attempts"]] == ["incomplete"]
    changed = read(WRITER_BATCH)
    del changed["earlier_attempts"]
    with pytest.raises(ValueError, match="Missing pre-cohort"):
        summary(changed, plan_file=PLAN.with_name(WRITER_BATCH.name))


def test_writer_grades_keep_exact_matches_and_new_claims_separate():
    from eval.web_v5_review import WRITER_BATCH, checked_review, evaluate

    prior = checked_review()
    current = checked_review(writer=True)
    assert current["scores"]["raw"]["inherited"] == 61
    assert current["scores"]["final"]["claims"] == {"correct": 82, "incorrect": 4, "unsupported": 1}
    for name, added in (("python", {"PY24-A16", "PY24-A17", "PY24-A26"}),
                        ("gomorrah", {"opera-origin_url", "chrome-origin_url"})):
        old = set(prior["scores"][name]["final"]["matched"])
        new = set(current["scores"][name]["final"]["matched"])
        assert new == old | added and not old & added
    row = next(r for r in current["cases"]["python"]["claims"] if r["origin"] == "component_v5")
    row["spans"][0][1] += 1
    with pytest.raises(ValueError, match="Different component review"):
        evaluate(current, batch_file=WRITER_BATCH)
    row.update(origin="technical_review", reason="modified")
    with pytest.raises(ValueError, match="must be retained"):
        evaluate(current, batch_file=WRITER_BATCH)


def test_cohort_breakdown_preserves_unreported_kinds_and_the_overall_denominator():
    from eval.web_v5_review import checked_review, reference_breakdown

    review = checked_review(writer=True)
    groups = reference_breakdown(review)
    assert {key: (m["correct"], m["missed"]) for key, m in groups.items()} == {
        "behavior": (40, 27), "ioc": (3, 1), "attack": (1, 3), "observation": (0, 1),
    }
    assert groups["observation"]["precision"] is None
    assert groups["observation"]["recall"] == 0
    assert groups["behavior"]["incorrect"] == 2 and groups["behavior"]["unsupported"] == 1
    review["scores"]["final"]["atomic"]["correct"] += 1
    with pytest.raises(ValueError, match="Per-kind counts"):
        reference_breakdown(review)


def test_field_replay_keeps_original_scores_and_decisions():
    from eval.web_v5_review import FIELD_BATCH, checked_review, evaluate, verify_arguments

    review = checked_review(field=True)
    assert review["scores"]["raw"]["inherited"] == 82
    assert review["scores"]["final"]["atomic"]["correct"] == 44
    assert review["scores"]["final"]["atomic"]["missed"] == 32
    case = review["cases"]["gomorrah"]
    assert [row["id"] for row in review["argument_recheck"]] == ["C44", "C45"]
    assert {row["id"] for row in case["claims"] if row["kept"]}.isdisjoint({"C44", "C45"})
    assert sum(case["responses"] for case in review["report_replay"].values()) == 109
    result = review["report_replay"]["gomorrah"]
    assert result["retained"] == 46 and result["verdict"] == "suspicious"
    result["verdict"] = "malicious"
    with pytest.raises(ValueError, match="Report replay"):
        verify_arguments(review, False)
    result["verdict"] = "suspicious"
    review["argument_recheck"][0]["signature"] = "0" * 64
    with pytest.raises(ValueError, match="Argument replay"):
        verify_arguments(review, False)
    row = next(row for row in case["claims"] if row["origin"] == "writer")
    row.update(origin="technical_review", reason="new assessment")
    with pytest.raises(ValueError, match="must be retained"):
        evaluate(review, batch_file=FIELD_BATCH)
