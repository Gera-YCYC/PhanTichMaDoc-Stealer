"""Negative controls for source joins and for reusing a development grade."""

from copy import deepcopy

import pytest

from eval import transfer_report_audit as audit
from stealer_agent import flow_review as flow


def upload_case():
    rows = {
        10: 'string suffix = "/demo/file.txt?key=" + label;',
        11: "WebClient reader = new WebClient();",
        12: "try",
        13: "{",
        14: "byte[] result = reader.UploadFile(baseUri + suffix, inputFile);",
    }
    fact = {
        "operation": "file_upload",
        "api": "System.Net.WebClient.UploadFile(String,String)",
        "result": {"meaning": "response_body_bytes"},
        "inputs": {
            "address_expression": "baseUri + suffix",
            "file_path_expression": "inputFile",
        },
        "ranges": [{"line": n, "end_line": n} for n in (11, 14)],
    }
    return {"evidence_id": "test", "line_map": rows}, fact


def test_prefix_needs_a_bound_call():
    rec, fact = upload_case()
    prefix, ref = flow.upload_prefix(rec, fact)
    assert (prefix, ref["line"], ref["end_line"]) == ("/demo/file.txt?key=", 10, 14)


@pytest.mark.parametrize(
    ("line", "replacement"),
    [
        (10, 'string suffix = "/file.txt?key=secret" + label;'),
        (10, 'string suffix = "https://example.invalid/file.txt?key=" + label;'),
        (11, "WebClient another = new WebClient();"),
        (12, "suffix = newValue;"),
        (12, "[REDACTED-PRIVATE-FRAGMENT]"),
        (13, None),
        (14, "byte[] result = reader.UploadFile(other + suffix, inputFile);"),
        (14, "byte[] result = reader.UploadFile(baseUri + suffix, other);"),
        (14, "reader.UploadFile(baseUri + suffix, inputFile); next();"),
    ],
)
def test_ambiguous_or_incomplete_call_has_no_claim(line, replacement):
    rec, fact = upload_case()
    if replacement is None:
        del rec["line_map"][line]
    else:
        rec["line_map"][line] = replacement
    assert flow.upload_prefix(rec, fact) is None


def test_malformed_address_is_not_an_observation():
    rec, fact = upload_case()
    fact["inputs"]["address_expression"] = None
    assert flow.upload_prefix(rec, fact) is None


def test_message_edges_from_distinct_sources_do_not_compose(monkeypatch):
    roles = [
        "helper_attachment",
        "open_argument",
        "read_to_payload",
        "attach",
        "serialize",
    ]
    trail = [
        {"eid": "one", "line": n, "end": n, "role": role}
        for n, role in enumerate(roles, 1)
    ]
    send = [{"eid": "two", "line": n, "end": n} for n in (5, 6)]
    edges = [
        {"id": "archive-message", "status": "supported", "trail": trail},
        {"id": "message-send", "status": "supported", "refs": send},
    ]
    monkeypatch.setattr(flow, "ledger", lambda *_: {"edges": edges})
    records = {
        "one": {
            "evidence_id": "one",
            "line_map": {n: "local view" for n in range(1, 7)},
        }
    }
    assert [p["route"] for p in flow.candidates(records, "sample")] == [
        "attachment_payload"
    ]


def test_graded_coordinates_must_contain_the_frozen_witness():
    receipt = deepcopy(audit.read(audit.PUBLIC)["trial"])
    receipt["cases"][0]["rows"][0]["ranges"] = [[82, 82]]
    with pytest.raises(ValueError, match="reference coverage"):
        audit.audit(receipt)


@pytest.mark.parametrize("edge_status,unresolved,expect_link", [
    ("partial", "file_presence_at_archive_time", False),
    ("supported", "file_presence_at_archive_time", False),
    ("supported", None, True),
])
def test_python_chain_requires_archive_evidence(monkeypatch, edge_status, unresolved, expect_link):
    roles = [
        "helper_archive",
        "path",
        "archive",
        "return",
        "caller_result",
        "caller_argument",
        "helper_attachment",
        "open_argument",
        "read_to_payload",
        "attach",
        "serialize",
    ]
    trail = [
        {"eid": "ev_0123456789abcdef", "line": 20 + i, "end": 20 + i, "role": role}
        for i, role in enumerate(roles)
    ]
    serialize = trail[-1]
    edges = [
        {
            "id": "rows-process",
            "status": "supported",
            "argument_check": {
                "column": "password_value",
                "index": 2,
                "position": 0,
                "roles": {"query": 5, "rows": 6, "argument": 7, "parameter": 1, "operation": 3},
                "refs": [{"eid": "ev_0123456789abcdef", "line": 5, "end": 7}],
            },
        },
        {
            "id": "process-write",
            "status": "supported",
            "result_flow": {"refs": [{"eid": "ev_0123456789abcdef", "line": 7, "end": 12}]},
        },
        {
            "id": "write-archive",
            "status": edge_status,
            "path_check": {
                "unresolved": unresolved,
                "roles": {"source_call": 10, "writer_call": 12, "writer": 14, "open": 15, "write": 16,
                          "archive": 22, "archive_call": 24},
                "refs": [{"eid": "ev_0123456789abcdef", "line": 12, "end": 16}],
            },
        },
        {"id": "archive-message", "status": "supported", "trail": trail},
        {
            "id": "message-send",
            "status": "supported",
            "refs": [
                {"eid": "ev_0123456789abcdef", "line": serialize["line"], "end": serialize["end"]},
                {"eid": "ev_0123456789abcdef", "line": serialize["line"] + 2, "end": serialize["line"] + 2},
            ],
        },
    ]
    monkeypatch.setattr(flow, "ledger", lambda *_: {"edges": edges})
    records = {
        "ev_0123456789abcdef": {
            "evidence_id": "ev_0123456789abcdef",
            "status": "ok",
            "sample_sha256": "a" * 64,
            "line_map": {n: f"line_code_{n}()" for n in range(1, 40)},
        }
    }
    found = [p for p in flow.candidates(records, "a" * 64) if p["route"] == "collection_to_send_chain"]
    if expect_link:
        assert len(found) == 1
        assert "password_value" in found[0]["text"]
        assert len(found[0]["evidence"]) == 5
    else:
        assert found == []


def test_dotnet_path_upload_chain_rejects_reassigned_variable(monkeypatch):
    from hashlib import sha256
    from stealer_agent.journal import canonical
    from stealer_agent.investigation import exfiltration_chains

    digest = "b" * 64
    out_sha = "c" * 64
    lines = {
        10: 'string pwd = reader.GetString("password_value");',
        11: 'File.WriteAllText(outPath, pwd);',
        12: 'WebClient client = new WebClient();',
        13: 'client.UploadFile(endpoint, outPath);',
    }
    def make_fact(op, api, inputs, span_lines):
        rows = [[n, lines[n]] for n in span_lines]
        body = {
            "backend": "static-operation-facts/7",
            "evidence_id": "ev_abcdef0123456789",
            "sample_sha256": digest,
            "output_sha256": out_sha,
            "operation": op,
            "api": api,
            "binding": "direct",
            "inputs": inputs,
            "result": {"meaning": "ok"},
            "ranges": [{"line": n, "end_line": n} for n in span_lines],
            "rows_sha256": sha256(canonical(rows)).hexdigest(),
        }
        return {**body, "fact_id": "op_" + sha256(canonical(body)).hexdigest()[:16]}

    rec = {
        "evidence_id": "ev_abcdef0123456789",
        "tool": "decompile_dotnet",
        "status": "ok",
        "sample_sha256": digest,
        "output_sha256": out_sha,
        "line_map": dict(lines),
        "operation_facts": [
            make_fact("reader_named_field", "SQLiteDataReader.GetString", {"column": "password_value"}, [10]),
            make_fact("file_write", "System.IO.File.WriteAllText", {"file_path_expression": "outPath"}, [11]),
            make_fact("file_upload", "System.Net.WebClient.UploadFile(String,String)", {"file_path_expression": "outPath"}, [12, 13]),
        ],
    }
    chains = exfiltration_chains({"edges": []}, {"ev_abcdef0123456789": rec}, digest)
    assert len(chains) == 1 and chains[0]["kind"] == "dotnet_path_upload_chain"

    unrelated = deepcopy(rec)
    unrelated["line_map"][11] = "File.WriteAllText(outPath, unrelatedValue);"
    # Recompute the evidence hash so content binding, not a stale hash, is tested.
    unrelated_write = unrelated["operation_facts"][1]
    unrelated_write["inputs"]["data_expression"] = "unrelatedValue"
    unrelated_write["rows_sha256"] = sha256(canonical([[11, unrelated["line_map"][11]]])).hexdigest()
    body = {key: value for key, value in unrelated_write.items() if key != "fact_id"}
    unrelated_write["fact_id"] = "op_" + sha256(canonical(body)).hexdigest()[:16]
    assert exfiltration_chains({"edges": []}, {rec["evidence_id"]: unrelated}, digest) == []

    # Reassignment between write and upload must break the chain.
    reassigned = deepcopy(rec)
    reassigned["line_map"][12] = 'outPath = "other.txt";'
    assert exfiltration_chains({"edges": []}, {"ev_abcdef0123456789": reassigned}, digest) == []

    # When the chain claim is approved through role_evidence LINK + enforce_stealer_support, malicious verdict is retained.
    from stealer_agent.role_evidence import LINK, review_pair
    from stealer_agent.verdict_support import enforce_stealer_support

    proposals = [p for p in flow.candidates({"ev_abcdef0123456789": rec}, digest) if p["route"] == "collection_to_send_chain"]
    assert len(proposals) == 1
    chain_claim = {"id": "C3", "kind": "behavior", "value": "", "technique_id": "", "text": proposals[0]["text"], "evidence": proposals[0]["evidence"]}
    link_decision = review_pair(
        chain_claim,
        LINK,
        {"ev_abcdef0123456789": rec},
        digest,
        lambda *_: {"sensitive_source": "L1", "binding_to_payload": "L2", "send": "L4", "supports": True},
    )
    assert link_decision["status"] == "supported_by_review"
    report = {
        "verdict": "malicious",
        "verdict_claim_ids": ["C1", "C2", "C3"],
        "claims": [
            {"id": "C1", "kind": "behavior"},
            {"id": "C2", "kind": "behavior"},
            chain_claim,
        ],
        "validation_notes": [],
    }
    enforced = enforce_stealer_support(
        report,
        {
            "sensitive_collection_claim_ids": ["C1"],
            "outbound_transfer_claim_ids": ["C2"],
            "data_link_claim_ids": ["C3"],
        },
    )
    assert enforced["verdict"] == "malicious" and not enforced["verdict_support_missing"]
