import copy
import hashlib
import json
from pathlib import Path

import pytest

from stealer_agent.module_scope import literal_scope
from stealer_agent.source_verdict import assess
from vm_tools.analyzers import python_ast


def evidence():
    path = (
        Path(__file__).resolve().parents[1]
        / "fixtures/safe/rich_reference/rich_export_format.py"
    )
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    rows, backend, _ = python_ast(data)
    records = {
        "ev": {
            "tool": "python_ast",
            "status": "ok",
            "backend": backend,
            "sample_sha256": sha,
            "output_sha256": hashlib.sha256(rows.encode()).hexdigest(),
            "line_map": dict(enumerate(rows.splitlines(), 1)),
        }
    }
    line = literal_scope(records, sha)["line"]
    claim = {
        "id": "C1",
        "kind": "observation",
        "evidence": [
            {
                "evidence_id": "ev",
                "line": line,
                "quote": records["ev"]["line_map"][line],
            }
        ],
    }
    identity = {
        "sha256": sha,
        "size_bytes": len(data),
        "format": "Python source",
        "backend": "stdlib-header-inspection",
        "is_dotnet": False,
    }
    report = {"verdict": "inconclusive", "claims": [claim], "rejected_claims": []}
    return report, records, sha, identity


def test_either_interpretation_can_be_retained_from_model():
    for verdict, scope, count, status in [
        ("benign", "whole_python_source", 4, "confirmed"),
        ("inconclusive", "unknown", 4, "unconfirmed"),
        ("benign", "part_of_file", 4, "unconfirmed"),
        ("benign", "whole_python_source", 3, "unconfirmed"),
    ]:
        answer = {"verdict": verdict, "scope": scope, "stores": count}
        result = assess(
            *evidence(),
            lambda *a, answer=answer: answer,
        )
        assert result["status"] == status
        assert result["refs"][1]["line"] == result["refs"][0]["line"] + 1


@pytest.mark.parametrize(
    "change",
    [
        "size",
        "hash",
        "pyinstaller",
        "pe",
        "claim",
        "rejected",
        "missing",
        "old",
        "damaged",
    ],
)
def test_partial_or_conflicting_sources_are_ineligible(change):
    report, records, sha, identity = evidence()
    scope = literal_scope(records, sha)
    n = scope["line"] + 1
    if change == "size":
        identity["size_bytes"] -= 1
    elif change == "hash":
        identity["sha256"] = "b" * 64
    elif change == "pyinstaller":
        identity["pyinstaller_cookie_present"] = True
    elif change == "pe":
        identity["format"] = "PE .NET"
    elif change == "claim":
        report["claims"][0]["kind"] = "behavior"
    elif change == "rejected":
        report["rejected_claims"] = [copy.deepcopy(report["claims"][0])]
    elif change == "missing":
        del records["ev"]["line_map"][n]
    elif change == "old":
        records["ev"]["backend"] = "python-ast/2"
    elif change == "damaged":
        row = json.loads(records["ev"]["line_map"][n])
        row["returns_none"] = False
        records["ev"]["line_map"][n] = json.dumps(row)
    assert (
        assess(
            report,
            records,
            sha,
            identity,
            lambda *a: pytest.fail("Unverified model input"),
        )
        is None
    )


@pytest.mark.parametrize(
    "source",
    [
        b"x = str(1)",
        b"x = 'data'\nprint(x)",
        b"__debug__ = 'x'",
        b"__name__='x'",
        b"# coding: latin-1\nx='v'",
        b"x = '\\x00'\nimport os",
    ],
)
def test_program_mark_is_absent_for_other_inputs(source):
    text, _, _ = python_ast(source)
    assert "LiteralStoreProgram" not in text
