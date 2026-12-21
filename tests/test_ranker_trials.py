"""Regression tests for the six-attempt comparison. No generated run is used as a lab result."""
from copy import deepcopy

import pytest

from eval.consecutive_runs import PUBLIC, digest, read
from eval.ranker_trials import COSTS, SCORES, code_changes, compare_trials, search_choice, trace
from stealer_agent.journal import Journal
from stealer_agent.ranker_policy import BASELINE_SHA, CANDIDATE_SHA


def review_journal(tmp_path, *, legacy, calls=2, prompt=12, review_reply="ok", incoming=5):
    journal = Journal(tmp_path / "review")
    journal.append("run_started", config={})
    phase = {} if legacy else {"phase": "react"}
    journal.append("model_request", step=1, **phase)
    journal.append("model_response", step=1, metrics={"prompt_tokens": incoming, "completion_tokens": 3}, **phase)
    review = {"prompt_tokens": 7, "completion_tokens": 2}
    if not legacy:
        journal.append("model_request", step=2, phase="legacy_semantic_review")
        journal.append("model_response", step=2, phase="legacy_semantic_review", response="ok", metrics=review)
    journal.append("local_semantic_check", response=review_reply, metrics=review)
    totals = dict(model_calls=calls, tool_calls=0, tool_errors=0, elapsed_s=1, prompt_tokens=prompt, completion_tokens=5)
    last = journal.append("run_finished", result={"metrics": totals})
    return trace(journal.path, {"journal_tip": last["sha256"], "config": digest({}), "status": "completed"})


@pytest.mark.parametrize("legacy", [True, False])
def test_semantic_review_counts_once_in_both_journal_formats(tmp_path, legacy):
    result = review_journal(tmp_path, legacy=legacy)
    assert result["standalone_checks"] == int(legacy)
    assert result["requests"] == result["responses"] == (1 if legacy else 2)
    assert result["cost"]["model_calls"] == 2
    assert result["cost"]["prompt_tokens"] == 12
    assert result["cost"]["completion_tokens"] == 5
    assert any("thiếu tên giai đoạn" in issue for issue in result["issues"]) == legacy


@pytest.mark.parametrize("legacy, change", [
    (True, {"prompt": 5}), (True, {"calls": 1}), (False, {"calls": 3}), (False, {"prompt": 19}),
])
def test_mismatched_review_totals_are_rejected(tmp_path, legacy, change):
    with pytest.raises(ValueError, match="Tổng số"):
        review_journal(tmp_path, legacy=legacy, **change)


def test_review_has_to_match_the_recorded_model_reply(tmp_path):
    with pytest.raises(ValueError, match="Kết quả duyệt"):
        review_journal(tmp_path, legacy=False, review_reply="different")


def test_missing_usage_is_not_counted_as_zero(tmp_path):
    result = review_journal(tmp_path, legacy=False, incoming=None, prompt=None)
    assert result["cost"]["prompt_tokens"] is None
    assert any("Thiếu số liệu" in issue for issue in result["issues"])


def comparison_rows():
    # Reuse archived claim sets to exercise the aggregator without writing any new journals.
    original = read(PUBLIC)["20261128T073934_730537f9"]["attempts"]
    rows = []
    for mode in ("baseline", "consensus"):
        for trial in deepcopy(original):
            trial.update(mode=mode, run=mode + trial["run"], issues=[], code="same", settings="same",
                         cost=dict.fromkeys(COSTS, 1), grade=None)
            rows.append(trial)
    return rows


def test_missing_or_interrupted_attempt_blocks_comparison():
    trials = comparison_rows()
    assert compare_trials(trials[:5], None)["measurements"] is None
    trials[2]["status"] = "no_terminal_event"
    result = compare_trials(trials, None)
    assert result["measurements"] is None and result["scores"] is None
    assert any("chưa hoàn tất" in text for text in result["reasons"])


def test_code_drift_reports_safe_module_names_only():
    baseline = {"vm_tools/code_ranker.json": "a", "stealer_agent/engine.py": "b"}
    changed = {"vm_tools/code_ranker.json": "a", "stealer_agent/engine.py": "c",
               "vm_tools/other.py": "d", "private/local.txt": "e", "vm_tools/../hidden.py": "f"}
    assert code_changes(baseline, changed) == {
        "count": 4, "modules": ["stealer_agent/engine.py", "vm_tools/other.py"]}
    assert code_changes(baseline, {}) is None


@pytest.mark.parametrize("field, value", [
    ("mode", "baseline"), ("settings", "different"), ("model", "different"), ("code", "different"),
    ("vm", None), ("isolated", False), ("issues", ["missing checkpoint"]),
])
def test_attempts_must_be_comparable(field, value):
    trials = comparison_rows()
    trials[4][field] = value
    assert compare_trials(trials, "malicious")["measurements"] is None


def test_repeated_attempt_or_unverified_quote_cannot_pass():
    rows = comparison_rows()
    with pytest.raises(ValueError, match="Lặp"):
        compare_trials([rows[0], *rows[:5]], None)
    rows[2]["claims"][0]["spans"][0]["quote_match"] = "unverified"
    assert compare_trials(rows, None)["measurements"] is None


def test_grade_comparison_requires_identical_reference_and_all_six_worksheets():
    rows = comparison_rows()
    rows[-1]["cost"]["host_peak_rss_bytes"] = None
    partial = compare_trials(rows, None)
    assert partial["measurements"]["baseline"]["stability"]["ratio"] == .70
    assert partial["measurements"]["consensus"]["cost"]["host_peak_rss_bytes"] is None
    assert partial["scores"] is None
    for i, row in enumerate(rows):
        row["grade"] = {"reference": "one", "matched": ["U1"] if i < 3 else ["U2"],
                        "metrics": dict.fromkeys(SCORES, i / 10), "coverage": .5, "missed": 1}
    rows[-1]["grade"]["reference"] = "two"
    assert compare_trials(rows, None)["scores"] is None
    rows[-1]["grade"]["reference"] = "one"
    result = compare_trials(rows, None)
    assert result["scores"]["consensus"]["f1"] == pytest.approx(.4)
    assert result["changes"] == [{"unit": "U1", "before": 3, "after": 0},
                                {"unit": "U2", "before": 0, "after": 3}]


def test_cli_flag_without_returned_position_metadata_is_not_proof_of_use():
    args = {"query": "render", "evidence_id": "example"}
    request = {"arguments": args}
    raw = {"status": "ok", "tool": "decompile_python", "search_query": "render", "evidence_id": "example",
           "retrieval_model_sha256": BASELINE_SHA}
    assert search_choice(request, raw, False) == "deployed"
    args["consensus_ranker"] = True
    with pytest.raises(ValueError, match="Missing ranker comparison"):
        search_choice(request, raw, True)
    raw.update(ranker_comparison={"deployed": [1, 21], "candidate": [1, 48], "selected": "candidate"},
               retrieval_model_sha256=CANDIDATE_SHA, total_lines=48, hit_count=3,
               search_groups=[{"anchor_line": 1}, {"anchor_line": 48}], lines=[{"line": 1}, {"line": 48}])
    assert search_choice(request, raw, True) == "candidate"
    args["query"] = "another"
    with pytest.raises(ValueError, match="khác lệnh"):
        search_choice(request, raw, True)
