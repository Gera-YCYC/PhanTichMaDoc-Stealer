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
