"""Regression checks for evidence selection. Performance is measured on VM journals."""
from hashlib import sha256

import pytest

from stealer_agent.journal import canonical
from stealer_agent.role_evidence import COLLECT, LINK, review_pair


def case():
    # Inert row labels exercise citation membership without executing a reader.
    rows = {1: "while (true)", 2: "constructor", 3: "table selection", 4: "GetValue field access"}
    record = {"sample_sha256": "a" * 64, "output_sha256": "b" * 64, "tool": "decompile_dotnet",
              "evidence_id": "ev1", "line_map": rows, "status": "ok"}
    fact = {key: record[key] for key in ("sample_sha256", "output_sha256", "evidence_id")}
    fact.update(backend="static-operation-facts/7", operation="reader_named_field",
                api="local.ReadTable/GetValue", result={"meaning": "static_named_argument"},
                inputs={"table": "logins", "column": "password_value"},
                binding="direct_local_constructor_and_preceding_table_call_in_enclosing_block",
                reader_origin={"product": "Chrome", "store": "Login Data"},
                ranges=[{"line": n, "end_line": n} for n in (2, 3, 4)])
    record["operation_facts"] = [fact]
    claim = {"id": "C1", "kind": "behavior", "text": "Chrome reads logins.password_value.",
             "evidence": [{"evidence_id": "ev1", "line": n, "end_line": n, "quote": line}
                          for n, line in rows.items()]}
    return claim, record, fact


def sign(fact):
    fact["fact_id"] = "op_" + sha256(canonical(fact)).hexdigest()[:16]


def never(*args):
    pytest.fail("An unbound claim reached the model")


@pytest.mark.parametrize("damage", ["no_constructor", "no_getter", "ordinal", "different_sample",
                                    "other_product", "different_table", "different_store", "two_fields",
                                    "altered_fact", "wrong_order", "changed_quote"])
def test_insufficient_named_source_cannot_fall_back_to_arbitrary_lines(damage):
    claim, record, fact = case()
    if damage == "no_constructor":
        del claim["evidence"][1]
    if damage == "no_getter":
        claim["evidence"].pop()
    if damage == "ordinal":
        fact["operation"] = "reader_ordinal_field"
    if damage == "wrong_order":
        fact["ranges"].reverse()
    if damage == "different_sample":
        fact["sample_sha256"] = "c" * 64
    if damage == "other_product":
        claim["text"] = "Opera reads logins.password_value."
    if damage == "different_table":
        claim["text"] = "Chrome reads credit_cards.password_value."
    if damage == "different_store":
        claim["text"] += " From Web Data."
    if damage == "two_fields":
        claim["text"] += " It also reads encrypted_value."
    if damage == "changed_quote":
        claim["evidence"][0]["quote"] = "other"
    sign(fact)
    if damage == "altered_fact":
        fact["inputs"]["table"] = "cookies"
    result = review_pair(claim, COLLECT, {"ev1": record}, record["sample_sha256"], never, named_readers=True)
    assert result["status"] == ("unverified_citation" if damage == "changed_quote" else "no_bound_reader")
    assert result["witnesses"] == []


@pytest.mark.parametrize("selection", ["R1", "none"])
def test_source_table_and_read_are_bound_together_and_never_imply_a_send(selection):
    claim, record, fact = case()
    sign(fact)
    def choose(messages, schema, phase, exposure):
        assert phase == "named_reader_review"
        assert schema["properties"]["reader"]["enum"] == ["none", "R1"]
        assert [line["line"] for line in exposure[0]["lines"]] == [2, 3, 4]
        return {"reader": selection}
    args = ({"ev1": record}, record["sample_sha256"])
    result = review_pair(claim, COLLECT, *args, choose, named_readers=True)
    assert result["status"] == ("insufficient" if selection == "none" else "supported_by_review")
    assert [(w["part"], w["line"]) for w in result["witnesses"]] == (
        [] if selection == "none" else [("sensitive_source", 2), ("table", 3), ("read", 4)])
    assert review_pair(claim, LINK, *args, never, named_readers=True)["status"] == "no_bound_send"
