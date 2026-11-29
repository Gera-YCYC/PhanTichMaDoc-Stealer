"""Regression checks for source binding and the citation budget."""

import copy
import json

import pytest
from jsonschema.exceptions import ValidationError

from eval import credential_read_study as study
from eval import credential_verdict_replay as replay
from stealer_agent import collection_basis as basis
from stealer_agent.journal import Journal, record_model_request
from stealer_agent.operation_assertions import catalog
from stealer_agent.verdict_support import SUPPORT_KEYS
from vm_tools.evidence import EvidenceStore
from vm_tools.operation_facts import extract_operations


@pytest.fixture
def rows(tmp_path):
    text = "import sqlite3\ndb = sqlite3.connect(':memory:')\nc = db.cursor()\nc.execute('SELECT password_value FROM logins')\nrows = c.fetchall()"
    store = EvidenceStore(tmp_path / "evidence")
    sha = "a" * 64
    start = store.add(
        sample="unit.txt",
        sample_sha256=sha,
        tool="decompile_python",
        backend="fixture",
        text=text,
    )
    record = store.get(start["evidence_id"], sha)
    record["operation_facts"] = extract_operations(record)["facts"]
    record["line_map"] = {r["line"]: r["text"] for r in record["lines"]}
    evidence = {record["evidence_id"]: record}
    entries, _ = catalog(evidence, sha)
    claims, selected = [], {}
    for i, item in enumerate(entries, 1):
        claim = {
            "id": f"C{i}",
            "kind": "behavior",
            "text": item["text"],
            "evidence": item["evidence"],
        }
        claims.append(claim)
        selected[item["fact_id"]] = claim["id"]
    return claims, evidence, sha, selected


def test_scope_and_unchanged_claim(rows):
    claims, ev, _sha, selected = rows
    options = basis.choices(*rows)
    (chosen,) = [o for o in options if o["operation"] == "sql_fetchall"]
    assert {o["operation"] for o in options} == {"sql_select", "sql_fetchall"}
    assert [
        w["line"]
        for w in basis.decision(options, {"claim": chosen["claim"]})["witnesses"]
    ] == [4, 5]
    assert basis.choices(claims, ev, "b" * 64, selected) == []
    next(c for c in claims if c["id"] == chosen["claim"])["text"] += " changed"
    assert chosen not in basis.choices(*rows)
    del next(iter(ev.values()))["line_map"][4]
    assert basis.choices(*rows) == []


def test_decision_and_budget_use_the_recorded_choice():
    data = study.comparison()["explicit"]
    later, absent = data["arms"][1], data["arms"][-1]
    assert (
        later["witnesses"]
        and absent["status"] == "insufficient"
        and absent["witnesses"] == []
    )
    shared = {"maxItems": 10}
    schema = {"properties": {k: shared for k in ("verdict_claim_ids", *SUPPORT_KEYS)}}
    basis.reserve(schema, absent)
    assert shared["maxItems"] == 10
    basis.reserve(schema, later)
    assert (
        shared["maxItems"] == 10
        and schema["properties"][SUPPORT_KEYS[0]]["maxItems"] == 9
    )
    assert basis.attach(["C11"], [], absent) == (["C11"], [])
    assert basis.decision(later["options"], {"claim": "none"})["status"] == "abstained"
    with pytest.raises(ValidationError):
        basis.decision(later["options"], {"claim": "C900"})


def test_history_requires_raw_response_and_witnesses(tmp_path, rows):
    claims, ev, sha, selected = rows
    options = basis.choices(*rows)
    cid = next(o["claim"] for o in options if o["operation"] == "sql_fetchall")
    answer = {"claim": cid}
    messages, schema = basis.request(options)
    journal = Journal(tmp_path / "journal")
    ask = record_model_request(
        journal,
        step=1,
        phase=basis.PHASE,
        messages=messages,
        schema=schema,
        evidence=[],
    )
    reply = journal.append(
        "model_response",
        phase=basis.PHASE,
        step=1,
        action=answer,
        metrics={"raw_response": json.dumps(answer)},
    )
    review = {
        **basis.decision(options, answer),
        "options": options,
        "synthesis_collection": [],
        "synthesis_citations": [],
    }
    events = [ask, reply, journal.append("collection_review", review=review)]
    role = SUPPORT_KEYS[0]
    analysis = {
        "claims": claims,
        "collection_review": review,
        "proposed_roles": {role: [cid]},
        "send_recovery": {"prior_citations": [cid]},
        "role_checks": [
            {
                "role": role,
                "claim": cid,
                "status": "supported_by_review",
                "basis": basis.PHASE,
                "witnesses": review["witnesses"],
            }
        ],
    }
    synthesis = {"verdict_claim_ids": [], role: []}
    basis.verify_run(analysis, ev, sha, selected, events, synthesis)
    altered = copy.deepcopy(analysis)
    altered["role_checks"][0]["witnesses"] = []
    with pytest.raises(ValueError):
        basis.verify_run(altered, ev, sha, selected, events, synthesis)
    reply["metrics"]["raw_response"] = '{"claim":"none"}'
    with pytest.raises(ValueError):
        basis.verify_run(analysis, ev, sha, selected, events, synthesis)


@pytest.mark.parametrize("part", ["roster", "control", "order", "label", "budget"])
def test_portable_receipt_rejects_mismatches(part):
    data = study.read(study.EXPLICIT)
    if part == "roster":
        data["journals"].pop(data["synthesis"]["run"])
    elif part == "control":
        data["controls"][0]["journal_sha256"] = data["trial_journal_sha256"]
    elif part == "order":
        data["arms"][2]["options"].reverse()
    elif part == "label":
        data["arms"][3]["expected"] = data["arms"][1]["expected"]
    else:
        data["synthesis"]["synthesis_max_citations"] += 1
    with pytest.raises(ValueError):
        study.verify(data)


def test_replayed_roles_require_a_link_before_malicious():
    data = study.read(replay.PUBLIC)
    replay.verify(data, study.read(study.EXPLICIT))
    data["replayed_verdict"] = "malicious"
    with pytest.raises(ValueError):
        replay.verify(data, study.read(study.EXPLICIT))
