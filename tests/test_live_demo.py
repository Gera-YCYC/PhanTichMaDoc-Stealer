"""Regression checks for mixing two real investigation IDs and overstating a stage review."""
import pytest

from eval.archive_technique import PUBLIC, dashboard, read
from lab_web import server
from stealer_agent.journal import Journal


def test_live_counters_are_bound_to_the_current_run_and_only_complete_rows(tmp_path, monkeypatch):
    run = "20261220T173258_8e6805e6"
    journal = Journal(tmp_path / run)
    monkeypatch.setattr(server, "directory", lambda _: journal.directory)
    journal.append("run_started", sample="sample.bin")
    journal.append("sample_binding", run=run)
    journal.append("model_request")
    journal.append("action_dispatched")
    journal.append("observation")
    journal.append("model_request")
    with journal.path.open("ab") as stream:
        stream.write(b'{"event":"action_dispatched"')
    counts = server.live_progress(run, "sample.bin")
    assert counts["tool_calls"] == 1
    assert counts["model_calls"] == 2
    with pytest.raises(ValueError, match="mã lượt"):
        server.live_progress("20261220T142726_7fb6bbe1", "sample.bin")
    with pytest.raises(ValueError, match="mẫu"):
        server.live_progress(run, "other.bin")


def test_archive_stage_requires_the_original_journal_and_all_reference_rows():
    receipt = read(PUBLIC)
    result = dashboard(receipt)
    assert [(r["best"], r["grouped"]) for r in result["rows"]] == [(19, 28), (15, 28), (19, 28)]
    receipt["stage"]["source_journal_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="Wrong stage source"):
        dashboard(receipt)
    receipt = read(PUBLIC)
    source = next(r for r in receipt["runs"] if r["run"] == result["run"])
    source["grouped"] = [r for r in source["grouped"] if r[0] != 276]
    with pytest.raises(ValueError, match="Missing A29 rows"):
        dashboard(receipt)


def test_archive_stage_cannot_be_scored_as_a_new_trial_or_complete_path():
    receipt = read(PUBLIC)
    receipt["stage"]["full_agent_run"] = True
    with pytest.raises(ValueError, match="Unbound technique review"):
        dashboard(receipt)
    receipt["stage"]["full_agent_run"] = False
    receipt["graph"]["complete_paths"] = 1
    with pytest.raises(ValueError, match="Unsupported full path"):
        dashboard(receipt)
