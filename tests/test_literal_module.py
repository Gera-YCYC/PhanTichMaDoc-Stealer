import hashlib
import json

import pytest

from stealer_agent.module_scope import literal_scope, review_empty_module
from stealer_agent.grounding import validate_report
from vm_tools.analyzers import python_ast


def scoped(data):
    text, backend, _ = python_ast(data)
    sha = hashlib.sha256(data).hexdigest()
    record = {"sample_sha256":sha, "backend":backend, "tool":"python_ast", "status":"ok",
              "output_sha256":"1" * 64, "line_map":dict(enumerate(text.splitlines(), 1))}
    return record, literal_scope({"ev":record}, sha)


def test_comments_and_string_data_have_distinct_semantics():
    ordinary = b'URL = "https://fixture.invalid/#intro"\n'
    record, a = scoped(ordinary)
    _, b = scoped(b"# ordinary notes\n" + ordinary)
    _, c = scoped(ordinary.replace(b"#intro", b"#part"))
    assert a["ast_sha256"] == b["ast_sha256"] != c["ast_sha256"]
    assert a["sample_sha256"] != b["sample_sha256"]
    assert a["sample_sha256"] not in record["line_map"][a["line"]]
    assert literal_scope({"ev":record}, "0" * 64) is None
    assert a["assignments"] == 1


@pytest.mark.parametrize("body", [
    "x = make()", "import os", "if True:\n x='y'", "o.x='1'", "a=b='v'", "a,b='v','w'",
    "x = f'{1}'", "x: str='v'", "# coding: utf-8\nx='v'", "#!/usr/bin/python\nx='v'",
    "x='v'\n" * 129, "#" + "x"*131072 + "\nx='v'",
], ids=["call", "import", "conditional", "attribute", "two-targets", "unpack", "format", "annotation",
        "encoding", "shebang", "statement-limit", "size-limit"])
def test_no_scope_for_other_modules(body):
    assert scoped(body.encode())[1] is None


def test_string_feature_cannot_claim_module_scope():
    record, _ = scoped(b"x='v'")
    record["line_map"] = {1:json.dumps({"node":"String", "text":record["line_map"][1]})}
    assert literal_scope({"ev":record}, record["sample_sha256"]) is None


def test_report_distinguishes_an_operation_from_a_url_observation():
    record, scope = scoped(b'url = "https://fixture.invalid/"')
    eid = "ev_" + "1"*16
    ref = {"evidence_id":eid, "line":1, "quote":record["line_map"][1]}
    claim = {"id":"C1", "kind":"behavior", "value":"", "technique_id":"",
             "text":"The program sends data.", "evidence":[ref]}
    observation = {**claim, "id":"C2", "kind":"observation", "text":"The source contains a URL literal."}
    raw = {"verdict":"suspicious", "claims":[claim, observation], "verdict_claim_ids":["C1"], "limitations":[]}
    checked = validate_report(raw, {eid:record}, record["sample_sha256"])
    assert checked["claims"] == [observation]
    assert checked["verdict"] == "inconclusive"
    assert checked["literal_module_scope"]["line"] == scope["line"]
    assert checked["rejected_claims"][0]["reasons"] == ["literal_only_module_supports_data_observation_not_operation"]
    legacy = validate_report(raw, {eid:{**record, "backend":"python-ast/1"}}, record["sample_sha256"])
    assert legacy["claims"] == [claim, observation]


@pytest.mark.parametrize("answer, supported", [
    ({"operation":"constant_assignment","count":1,"line":1}, True),
    ({"operation":"constant_assignment","count":1,"line":2}, False),
    ({"operation":"constant_assignment","count":True,"line":1}, False),
    ({"operation":"function_call","count":1,"line":1}, False), ({}, False),
])
def test_empty_report_requires_a_correct_structural_read(answer, supported):
    record, scope = scoped(b"x='v'")
    class Log:
        def append(self, event, **fields):
            assert event == "module_structure_review" and fields["supported"] is supported
    claim = review_empty_module(scope, {"ev":record}, lambda *args: answer, Log())
    assert bool(claim) is supported
    if claim:
        assert claim["kind"] == "observation" and claim["evidence"][0]["quote"] == record["line_map"][1]


def test_structural_card_binds_return_expression_to_source_without_literal_or_name():
    from stealer_agent.evidence_cards import return_card, select_cards

    src = b"def private_name(arg):\n    return f'private_text {arg}'\n"
    record, scope = scoped(src)
    assert scope is None
    rows = list(record["line_map"].values())
    assert len(rows) == 1 and "private_" not in rows[0]
    shape = json.loads(rows[0])
    assert (shape["source_line"], shape["declaration_line"], shape["expression"]) == (2, 1, "JoinedStr")
    evidence = {"ev": record}
    ref = select_cards(evidence)[0]["reference"]
    assert return_card([ref], evidence)
    record["backend"] = "python-ast/3"
    assert not return_card([ref], evidence)


@pytest.mark.parametrize("src,eligible", [
    (b"def f(x):\n return len(x)\n", True),
    (b"async def f(x):\n return x if x else None\n", True),
    (b"def f():\n return\n", False),
    (b"def f():\n pass\n", False),
    (b"def f(x):\n print(x)\n return x\n", False),
    (b"# empty\n", False),
    (b"def f():\n return 1\ndef g():\n return 2\n", False),
])
def test_only_use_structural_prompt_on_one_isolated_return(src, eligible):
    from stealer_agent.evidence_cards import return_card, select_cards

    record, scope = scoped(src)
    assert scope is None
    evidence = {"ev": record}
    ref = select_cards(evidence)[0]["reference"]
    assert return_card([ref], evidence) is eligible
