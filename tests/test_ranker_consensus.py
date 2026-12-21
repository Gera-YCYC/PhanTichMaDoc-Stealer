"""Exercise the real source rankers on inert text and check the retrospective receipt."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import pytest

from eval.ranker_consensus import OUTPUT, evaluate, read
from lab_web.cases import ranker_note
from lab_web.ranker_study import consensus_study, source_study
from lab_web.server import start
from scripts.verify_lab import GUEST_CHECK, runtime_files
from stealer_agent import cli
from stealer_agent.contracts import decision_schema, validate_action
from stealer_agent.ranker_policy import (
    BASELINE_SHA, CANDIDATE_SHA, WEIGHTS, candidate_model, choose, verify_selection,
)
from vm_tools.service import ToolService


@pytest.mark.parametrize("original, trial, expected", [
    ([], [], "deployed"), ([1], [1], "deployed"), ([1, 29], [1], "deployed"),
    ([1, 29], [32, 53], "deployed"), ([1], [22, 1], "candidate"),
    ([1, 29], [29, 1], "candidate"), ([1, 29], [1, 45], "candidate"),
])
def test_keep_the_complete_answer(original, trial, expected):
    assert choose(original, trial) == expected


@pytest.fixture
def source(tmp_path):
    text = ("\n" * 22).join(['render("hello")', 'name = "render"', 'renderer = 3'])
    data = text.encode()
    (tmp_path / "example.bin").write_bytes(data)
    service = ToolService({"sample_dir": str(tmp_path), "evidence_dir": str(tmp_path / "ev")})
    entry = service.store.add(sample="example.bin", sample_sha256=sha256(data).hexdigest(),
                              tool="decompile_python", backend="source-fixture", text=text)
    args = {"sample": entry["sample"], "evidence_id": entry["evidence_id"], "query": "render"}
    return service, args


def test_service_uses_selected_source_and_binds_journal(source):
    service, args = source
    original = service.call("search_evidence", args)
    assert original["retrieval_model_sha256"] == BASELINE_SHA
    assert ranker_note(args, original) == ""
    requested = dict(args, consensus_ranker=True)
    result = service.call("search_evidence", requested)
    assert result["retrieval_model_sha256"] == CANDIDATE_SHA
    assert verify_selection(result) == {"deployed": [1, 23], "candidate": [1, 45], "selected": "candidate"}
    assert result["output_sha256"] == original["output_sha256"]
    assert result["syntax_context"]["backend"] == "tree-sitter-context/3"
    assert "Chọn bản 10.000 tệp" in ranker_note(requested, result)
    for wrong in (args, dict(requested, query="other"), dict(requested, evidence_id="different")):
        with pytest.raises(ValueError):
            ranker_note(wrong, result)
    with pytest.raises(ValueError):
        ranker_note(requested, original)
    for invalid in (dict(result, retrieval_model_sha256=BASELINE_SHA),
                    dict(result, search_groups=[]), dict(result, lines=[]),
                    dict(result, ranker_comparison=dict(result["ranker_comparison"], candidate=[1, 2]))):
        with pytest.raises(ValueError):
            verify_selection(invalid)


def test_empty_and_non_source_searches(source):
    service, args = source
    empty = service.call("search_evidence", dict(args, query="absent", consensus_ranker=True))
    assert verify_selection(empty) == {"deployed": [], "candidate": [], "selected": "deployed"}
    entry = service.store.records[args["evidence_id"]]
    other = service.store.add(sample=entry["sample"], sample_sha256=entry["sample_sha256"],
                              tool="strings", backend="fixture", text="render")
    with pytest.raises(ValueError, match="code search"):
        service.store.search(other["evidence_id"], entry["sample_sha256"], "render", consensus_ranker=True)


def test_only_operator_can_pick_mode(source):
    _, args = source
    schema = decision_schema(args["sample"], ["search_evidence"], [args["evidence_id"]], False,
                             search_options={args["evidence_id"]: [args["query"]]})
    assert "consensus_ranker" not in json.dumps(schema)
    for option in ({"occurrence_order": True}, {"previous_anchors": [1]}):
        with pytest.raises(ValueError):
            validate_action({"action": "search_evidence", "reason": "Check selected source", "report": None,
                             "arguments": dict(args, consensus_ranker=True, **option)})
    for kind, fresh, consensus in [("yara", False, True), ("analyze", True, True), ("analyze", False, 1)]:
        with pytest.raises(ValueError, match="xếp hạng"):
            start(kind, args["sample"], fresh_context=fresh, consensus_ranker=consensus)


def test_cli_rejects_mixed_modes_before_lab_access(monkeypatch, tmp_path, capsys):
    config = tmp_path / "host.json"
    config.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["agent_react.py", "--config", str(config), "--sample", "example.bin",
                                     "--fresh-context", "--consensus-ranker"])
    with pytest.raises(SystemExit) as err:
        cli.main()
    assert err.value.code == 2
    assert "Choose one ranking mode" in capsys.readouterr().err


def test_vm_bundle_includes_only_the_verified_training_checkpoint(tmp_path):
    root = Path(__file__).resolve().parents[1]
    assert [p for p in runtime_files() if "training" in p.relative_to(root).parts] == [root / WEIGHTS]
    compile(GUEST_CHECK, "guest inventory", "exec")
    assert WEIGHTS in GUEST_CHECK
    fake = tmp_path / WEIGHTS
    fake.parent.mkdir(parents=True)
    fake.write_bytes(b"{}")
    with pytest.raises(ValueError, match="checkpoint differs"):
        candidate_model(tmp_path)


def test_recompute_before_showing_results():
    result = evaluate()
    assert result == read(OUTPUT)
    published = consensus_study(source_study())
    assert published["cases"] == result["cases"]
    assert sum(len(c["candidate_steps"]) for c in published["cases"].values()) == 6
    assert "scores" not in published["cases"]["aspnet"]
    for name in ("python", "gomorrah"):
        scores = published["cases"][name]["scores"]
        assert scores["consensus"]["found"] == 35
        assert scores["consensus"]["lost"] == []
    assert published["clean"]["test"]["scores"]["consensus"] == {
        "first": 914, "either": 949, "gained": 13, "lost": 4,
    }
