"""Feedback must be linked to the original anchor and preserve its held-out split."""

from hashlib import sha256
import json
from pathlib import Path
import pytest
from lab_web.cases import ROOT
from stealer_agent.journal import canonical, dump_json
from training import build_web_dataset as feedback


def test_feedback_verifies_anchor_and_never_moves_sample_to_train(
    tmp_path, monkeypatch
):
    original = json.loads(
        (ROOT / "training/corpus/code-reference-v1.json").read_bytes()
    )
    row = next(r for r in original["rows"] if r["split"] == "test")
    anchor = {**row, "end": row["line"], "fact": "anchor_review"}
    monkeypatch.setattr(
        feedback,
        "case",
        lambda run: {
            "sha": row["sample_sha256"],
            "sample": row["sample"],
            "anchors": [anchor],
        },
    )
    sample = {
        k: row[k] for k in ("sample", "sample_sha256", "tool", "line", "output_sha256")
    }
    sample.update(
        schema=1,
        run="test-run",
        fact=anchor["fact"],
        label_origin="operator_ui",
        created="2026-01-01",
        judgment="supports",
        retrieval={k: row[k] for k in ("features", "query", "anchor_sha256")},
    )
    labels = tmp_path / "labels"

    def save(r):
        dump_json(labels / (sha256(canonical(r)).hexdigest() + ".json"), r)

    save(sample)
    output = tmp_path / "corpus.json"
    feedback.build(labels, output)
    revised = json.loads(output.read_bytes())
    match = next(r for r in revised["rows"] if r["id"] == row["id"])
    assert (
        revised["web_review_count"] == 1
        and match["split"] == "test"
        and match["label"] == 1
    )
    save({**sample, "judgment": "irrelevant"})
    with pytest.raises(ValueError, match="Conflicting"):
        feedback.build(labels, output)


def test_no_feedback_cannot_train_candidate(tmp_path):
    with pytest.raises(ValueError, match="No source-verified"):
        feedback.build(tmp_path, tmp_path / "output.json")


def test_feedback_training_requires_train_labels_and_preserves_the_baseline(tmp_path, monkeypatch):
    """Exercise receipts with test-only votes; write everything under pytest's temp root."""
    from lab_web import ranker_study as web
    from training import train_web_ranker as trainer

    baseline = (ROOT / "vm_tools/code_ranker.json").read_bytes()
    deployed = tmp_path / "vm_tools/code_ranker.json"
    deployed.parent.mkdir()
    deployed.write_bytes(baseline)
    monkeypatch.setattr(web, "ROOT", tmp_path)
    monkeypatch.setattr(trainer, "ROOT", tmp_path)
    cases = {}
    monkeypatch.setattr(feedback, "case", cases.__getitem__)
    original = json.loads(web.ORIGINAL.read_bytes())
    labels = tmp_path / "evidence/local/web-feedback"

    def vote(run, row, judgment):
        anchor = {**row, "end":row["line"], "fact":"anchor_test"}
        cases[run] = {"sha":row["sample_sha256"], "sample":row["sample"], "anchors":[anchor]}
        receipt = {k:row[k] for k in ("sample", "sample_sha256", "tool", "line", "output_sha256")}
        receipt.update(schema=1, run=run, fact=anchor["fact"], label_origin="operator_ui",
                       created="2026-01-01", judgment=judgment,
                       retrieval={k:row[k] for k in ("features","query","anchor_sha256")})
        dump_json(labels / (sha256(canonical(receipt)).hexdigest() + ".json"), receipt)

    def fit():
        result = web.train_feedback()
        directory = tmp_path / "private/web-ranker" / result["run"]
        receipt = json.loads((directory / "receipt.json").read_bytes())
        assert sha256((directory / "candidate.json").read_bytes()).hexdigest() == result["model_sha256"]
        assert sha256((directory / "loss.json").read_bytes()).hexdigest() == receipt["loss_sha256"]
        assert not receipt["deployed"] and not receipt["qwen_weights_updated"]
        return result

    assert not web.feedback_status()["can_train"]
    held = next(r for r in original["rows"] if r["split"]=="test")
    vote("test", held, "supports")
    with pytest.raises(ValueError, match="train"):
        web.train_feedback()
    assert web.feedback_status()["counts"]["test"]==1
    train = next(r for r in original["rows"] if r["split"]=="train")
    vote("train", train, "irrelevant")
    assert web.feedback_status()["can_train"]
    first = fit()
    assert first["scores"]["test"]["after"]["n"]==1
    novel = {**held, "sample_sha256":"a"*64, "output_sha256":"b"*64}
    vote("new", novel, "name_only")
    assert web.feedback_status()["unassigned_samples"] == [novel["sample_sha256"]]
    assert not web.feedback_status()["can_train"]
    dump_json(tmp_path / "private/web-ranker/splits.json", {novel["sample_sha256"]:"test"})
    second = fit()
    assert second["run"] != first["run"] and first["model_sha256"] == second["model_sha256"]
    assert second["scores"]["test"]["after"]["n"]==2
    vote("train", train, "supports")
    assert web.feedback_status()["conflicts"]==1
    assert not web.feedback_status()["can_train"]
    assert deployed.read_bytes()==baseline
