import importlib.util
import copy
import json
from pathlib import Path
import pytest

def module(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parents[1] / "eval" / (name + ".py"))
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

def test_lecturer_four_label_math():
    labels = ["correct"] * 8 + ["incorrect", "unsupported", "missed", "missed"]
    rows = [{"sample_sha256": "a"*64, "claim_key": str(i), "label": label,
             "grounded": label == "correct", "reviewer": "unit-test", "truth_reference": "synthetic-only"}
            for i, label in enumerate(labels)]
    metrics = module("score").calculate({"claims": rows, "verdicts": []})["metrics"]
    assert metrics["precision"] == .8 and metrics["recall"] == .8
    assert metrics["f1"] == pytest.approx(.8) and metrics["hallucination_rate"] == .1
    assert metrics["verdict_accuracy"] is None

def test_empty_evaluation_does_not_claim_zero_errors():
    result = module("score").calculate({"claims": [], "verdicts": []})
    assert all(value is None for value in result["metrics"].values())
    assert not result["teacher_dataset_complete"]


def test_existing_source_audit_scores_identically_in_both_worksheet_formats():
    root = Path(__file__).resolve().parents[1]
    audit = json.loads((root / "eval/adjudications/python2024-qwen25-baseline.json").read_bytes())
    score = module("score").calculate
    split = {**audit, "claims":[r for r in audit["claims"] if r["label"]!="missed"],
             "missed_ground_truth_items":[r for r in audit["claims"] if r["label"]=="missed"]}
    assert score(split) == score(audit)
    assert score(split)["counts"]["missed"] == 5
    with pytest.raises(ValueError, match="Duplicate"):
        score({**audit, "missed_ground_truth_items":split["missed_ground_truth_items"]})


def test_journal_worksheet_keeps_a_fixed_denominator_and_verdict():
    from eval.run_worksheet import grade
    run = "test"
    source = {"worksheet_version":1, "dataset_origin":"unit-test", "run_id":run,
              "stage":"final", "journal_tip":"tip", "sample_sha256":"a"*64,
              "claims":[{"claim_key":"C1", "sample_sha256":"a"*64, "agent_claim":"unit test",
                         "grounded":None, "label":None, "reviewer":"", "truth_reference":""}],
              "missed_ground_truth_items":[], "reference_review":{"complete":False},
              "verdicts":[{"predicted":"suspicious", "sample_sha256":"a"*64}]}
    form = copy.deepcopy(source)
    form["claims"][0].update(label="correct", grounded=True, truth_reference="unit-only", reviewer="unit-test")
    form["verdicts"][0].update(expected="malicious", truth_reference="unit-only")
    with pytest.raises(ValueError,match="bỏ sót"):
        grade(form,source)
    form["reference_review"].update(complete=True, truth_reference="unit-only", reviewer="unit-test")
    form["missed_ground_truth_items"].append({"sample_sha256":"a"*64, "claim_key":"R2",
                                              "reviewer":"unit-test","truth_reference":"unit-only"})
    result = grade(form,source)
    assert result["metrics"]["recall"]==0.5 and result["metrics"]["verdict_accuracy"]==0.0
    altered = copy.deepcopy(form)
    altered["verdicts"][0]["predicted"]="malicious"
    with pytest.raises(ValueError,match="Verdict"):
        grade(altered,source)
    with pytest.raises(ValueError):
        grade({**form,"claims":[]},source)
    form["claims"][0]["agent_claim"]="different"
    with pytest.raises(ValueError,match="thay đổi"):
        grade(form,source)

def test_stability_requires_three_runs_same_input():
    with pytest.raises(ValueError):
        module("stability").calculate([])

def test_empty_stability_is_undefined():
    value = {"sample_sha256": "a"*64, "model": {"digest": "b"*64},
             "status": "completed_needs_review", "analysis": {"claims": [], "verdict": "inconclusive"}}
    calculate = module("stability").calculate
    assert calculate([{**value, "run_id":str(i)} for i in range(3)])["stability"] is None
    with pytest.raises(ValueError, match="different run"):
        calculate([{**value, "run_id":"reused"}]*3)
