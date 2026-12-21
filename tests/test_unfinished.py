"""A journal without a saved report must never become a completed case or a label."""
from hashlib import sha256
import json

import pytest

from lab_web import cases, unfinished
from stealer_agent.journal import Journal
from training.export_reviews import list_sources


RUN = "20261221T032403_1234abcd"
SAMPLE = "example.bin"
DIGEST = "a" * 64
REGISTRY = {SAMPLE: {"sha256": DIGEST, "evidence_kind": "unlabelled-vm-input"}}


@pytest.fixture
def journal(tmp_path, monkeypatch):
    monkeypatch.setattr(cases, "ROOT", tmp_path)
    monkeypatch.setattr(cases, "samples", lambda: REGISTRY)
    return Journal(tmp_path / "runs" / RUN)


def start(journal, run=RUN, digest=DIGEST):
    journal.append("run_started", sample=SAMPLE,
                   config={"expected_sample_sha256": digest, "neutral_sample_id": True})
    journal.append("sample_binding", sample=SAMPLE, run=run, expected_sha256=digest)


def test_unfinished_counts_only_complete_events_and_never_shows_payloads(journal):
    start(journal)
    journal.append("model_request", step=1, phase="react", messages=["PRIVATE_INPUT"])
    journal.append("model_response", step=1, phase="react", action={"detail": "PRIVATE_DECISION"})
    journal.append("action_dispatched", step=1, action="identify", arguments=["PRIVATE_ARGUMENT"])
    journal.append("observation", step=1, action="identify",
                   raw={"sample": SAMPLE, "sample_sha256": DIGEST, "status": "error", "lines": ["PRIVATE_ROW"]})
    journal.append("action_dispatched", step=2, action="search_evidence")
    journal.append("card_claim_proposed", claim={"text": "PRIVATE_FINDING"})
    journal.append("model_request", step=49, phase="card_review")
    with journal.path.open("ab") as stream:
        stream.write(b'{"sequence":10,"event":"model_response"')
    before = sha256(journal.path.read_bytes()).digest()
    assert unfinished.listing() == [{"sample": SAMPLE, "run": RUN}]
    row = unfinished.summary(RUN)
    assert row["bound"] and row["partial"] and not row["has_report"]
    assert (row["events"], row["step"], row["requests"], row["responses"]) == (9, 49, 2, 1)
    assert row["phase"] == "Duyệt nhận định"
    assert [call["status"] for call in row["calls"]] == ["error", None]
    assert (row["proposed"], row["reviewed"]) == (1, 0)
    assert "PRIVATE" not in json.dumps(row) and "verdict" not in row
    assert not cases.history() and not list_sources()
    assert sha256(journal.path.read_bytes()).digest() == before
    assert list(journal.directory.iterdir()) == [journal.path]


@pytest.mark.parametrize("issue", ["run", "hash", "observation", "modified", "invalid_line", "unpaired"])
def test_invalid_row_does_not_hide_other_journals_or_disclose_content(journal, issue):
    start(journal, run="20261221T032403_deadbeef" if issue == "run" else RUN,
          digest="b" * 64 if issue == "hash" else DIGEST)
    journal.append("action_dispatched", step=1, action="identify")
    journal.append("observation", step=2 if issue == "unpaired" else 1,
                   raw={"sample": SAMPLE, "sample_sha256": "b" * 64 if issue == "observation" else DIGEST,
                        "status": "ok", "lines": ["PRIVATE_ROW"]})
    if issue == "modified":
        journal.path.write_bytes(journal.path.read_bytes().replace(b"PRIVATE_ROW", b"PRIVATE_EDIT"))
    if issue == "invalid_line":
        with journal.path.open("ab") as stream:
            stream.write(b'{"PRIVATE_INVALID":}\n')
    other = "20261221T032410_98761234"
    start(Journal(journal.directory.parent / other), run=other)
    Journal(journal.directory.parent / "yara_real_abc123")
    assert [r["run"] for r in unfinished.listing()] == [other, RUN]
    with pytest.raises(ValueError, match="Chưa xác minh") as caught:
        unfinished.summary(RUN)
    assert "PRIVATE" not in str(caught.value)
    assert unfinished.summary(other)["events"] == 2


def test_legacy_journal_has_explicitly_weaker_binding(journal, monkeypatch):
    monkeypatch.setattr("stealer_agent.journal.utc_now", lambda: "2026-12-21T03:24:03+00:00")
    journal.append("run_started", sample=SAMPLE, config={"expected_sample_sha256": DIGEST})
    journal.append("model_request", step=1)
    assert unfinished.summary(RUN)["bound"] is False
    assert unfinished.summary(RUN)["phase"] is None


def test_refresh_rechecks_report_written_after_listing(journal):
    start(journal)
    assert unfinished.listing()
    report = {"sample": SAMPLE, "sample_sha256": DIGEST, "run_id": RUN,
              "evidence_kind": REGISTRY[SAMPLE]["evidence_kind"], "status": "completed",
              "model": {"tag": "qwen3:8b"}}
    journal.append("run_finished", result=report)
    assert unfinished.summary(RUN)["has_report"] is False
    (journal.directory / "report.redacted.json").write_text(json.dumps(report), encoding="utf8")
    assert unfinished.summary(RUN) == {"run": RUN, "has_report": True}
    assert not unfinished.listing()
    assert cases.history()[0]["run"] == RUN
