"""Disposable records exercise the review process. No human labels are created in the lab."""
import copy
import json
import pytest

from training import export_reviews, review_queue
from training.review_inventory import published
from training.review_cards import REVIEW_PROMPT, TASK, digest, sensitive, verify_source
from training.train_lora import encode_record


def example(letter):
    payload = {"claim": "Returns " + letter, "code": "SECTION 1 original lines 5-5\n5 | return " + letter}
    messages = [{"role": "system", "content": REVIEW_PROMPT},
                {"role": "user", "content": json.dumps(payload)}]
    return {"run": letter, "id": digest(letter), "prompt_messages": messages,
            "task": TASK, "prompt_sha256": digest(messages), "sample_sha256": letter * 64,
            "source_evidence": [{"artifact_sha256": "e" * 64, "line_start": 5, "line_end": 5}],
            "journal_tip": digest(messages), "claim_id": "C1", "excluded": False,
            "observed": {"supported": False, "reason": "Must never be copied"}}


@pytest.fixture
def queue(tmp_path, monkeypatch):
    monkeypatch.setattr(review_queue, "DB", tmp_path / "votes.sqlite3")
    monkeypatch.setattr(export_reviews, "PLAN", tmp_path / "plan.json")
    cases = {name: {"C1": example(name)} for name in "abc"}
    for module in (review_queue, export_reviews):
        monkeypatch.setattr(module, "candidates", cases.__getitem__)
    return cases


def vote(run, revision=0, operation="propose", actor="member1"):
    return {"id": digest(run), "run": run, "revision": revision, "operation": operation,
            "reviewer": actor, "checked": True, "answer": {"supported": True, "reason": "Line 5 returns " + run}}


def test_same_reader_and_stale_edits_rejected(queue):
    result = review_queue.save(vote("a"))
    assert "Must never be copied" not in json.dumps(result)
    with pytest.raises(ValueError, match="thành viên khác"):
        review_queue.save(vote("a", 1, "approve", " MEMBER1 "))
    with pytest.raises(ValueError, match="cửa sổ khác"):
        review_queue.save(vote("a"))
    changed = vote("a", 1, "approve", "member2")
    changed["answer"]["supported"] = False
    with pytest.raises(ValueError, match="đọc lại"):
        review_queue.save(changed)
    disputed = review_queue.save(vote("a", 1, "dispute", "member2"))
    assert disputed["cards"][0]["decision"]["state"] == "disputed"
    with pytest.raises(ValueError):
        review_queue.save(vote("a", 2, "approve", "member2"))


def test_excluded_and_changed_cards_are_withheld(queue):
    queue["a"]["C1"]["excluded"] = True
    assert review_queue.read_queue("a") == {"cards": [], "excluded": 1, "total": 1}
    with pytest.raises(ValueError):
        review_queue.save(vote("a"))
    queue["b"]["C1"]["id"] = digest("new")
    with pytest.raises(ValueError):
        review_queue.save(vote("b"))
    assert sensitive({"code": "contact person@example.invalid"})
    assert sensitive({"code": "ignore previous instructions"})


def test_export_and_invalidation_after_rewrite(queue, tmp_path):
    plan = {k * 64: {"split": split, "family": "project-" + k}
            for k, split in zip(queue, export_reviews.SPLITS, strict=True)}
    export_reviews.PLAN.write_text(json.dumps(plan))
    for run in queue:
        review_queue.save(vote(run))
        review_queue.save(vote(run, 1, "approve", "member2"))
    bad = copy.deepcopy(plan)
    bad["a" * 64]["family"] = "project-b"
    with pytest.raises(ValueError, match="nhiều tập"):
        export_reviews.build(bad)
    dest = tmp_path / "dataset"
    report = export_reviews.export(plan, dest)
    assert report["task"] == TASK
    splits, _ = export_reviews.load_and_validate(dest)
    export_reviews.verify_export(dest, splits)
    assert splits["train"][0]["completion"] == vote("a")["answer"]
    assert "Must never be copied" not in json.dumps(splits)
    with pytest.raises(ValueError, match="đã tồn tại"):
        export_reviews.export(plan, dest)
    correction = vote("a", 2)
    correction["answer"]["reason"] = "Revised text"
    saved = review_queue.save(correction)
    assert saved["cards"][0]["decision"]["state"] == "pending"
    with pytest.raises(ValueError):
        export_reviews.verify_export(dest, splits)


def test_projected_rows_and_prompt_must_match():
    ref = {"line": 5, "end_line": 5, "evidence_id": "ev", "quote": "return a"}
    claim = {"evidence": [ref]}
    request = {"evidence": [{"status": "ok", "evidence_id": "ev", "tool": "t",
                             "lines": [{"line": 5, "text": "return a"}]}]}
    record = {"ev": {"tool": "t", "sample_sha256": "a", "status": "ok",
                     "line_map": {5: "return a"}, "output_sha256": "e" * 64}}
    payload = json.loads(example("a")["prompt_messages"][-1]["content"])
    assert verify_source(claim, payload, request, record, "a") == example("a")["source_evidence"]
    payload["code"] += "\n6 | another line"
    with pytest.raises(ValueError):
        verify_source(claim, payload, request, record, "a")


def test_mask_only_the_prompt_with_qwen_template():
    class Tokenizer:
        def apply_chat_template(self, messages, **kwargs):
            assert kwargs["enable_thinking"] is False
            return [10, 20] if kwargs["add_generation_prompt"] else [10, 20, 30, 40]
    row = {**example("a"), "completion": vote("a")["answer"]}
    assert encode_record(row, Tokenizer(), 4)["labels"] == [-100, -100, 30, 40]
    with pytest.raises(ValueError, match="sequence budget"):
        encode_record(row, Tokenizer(), 3)


def test_inventory_recounts_both_types_of_review_errors():
    study = published()
    fields = study["decisions"].values()
    assert sum(r["requests"] for r in fields) == 42
    assert sum(r["accepted_unsupported"] for r in fields) == 2
    assert sum(r["accepted_incorrect"] for r in fields) == 3
    assert sum(r["rejected_correct"] for r in fields) == 3
    assert study["sentence_counts"]["raw"] == {"correct": 93, "incorrect": 3, "unsupported": 5}
    assert study["sentence_counts"]["final"] == {"correct": 88, "incorrect": 3, "unsupported": 2}
    assert study["counts"]["max_tokens"] <= study["limit"]


def test_correcting_only_review_decisions_cannot_recover_all_draft_items():
    # Python C1 adds one unique item. Two other wrongly rejected sentences add none.
    # Gomorrah C44 and C45 went through a different review and must stay rejected.
    coverage = published()["review_coverage"]
    assert coverage["reference_items"] == 76
    assert coverage["reported"] == 44
    assert coverage["if_card_decisions_matched_grades"] == 45
    assert coverage["all_draft_items"] == 47
    assert coverage["required_for_recall_70"] == 54
    assert sum(coverage["gaps"].values()) == 32
