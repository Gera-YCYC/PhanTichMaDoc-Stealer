"""Use inert C# text to check the two argument forms and lexical limits."""
import pytest

from stealer_agent.operation_assertions import render
from vm_tools.operation_dotnet import candidates
from lab_web.cases import reader_fields
from stealer_agent.journal import canonical
from hashlib import sha256


def fields(body):
    source = "class Example { void Run() { SQLite db = new SQLite(path); " + body + " } }"
    return [f for f in candidates(source.encode()) if f["operation"].startswith("reader_")]


def test_named_and_indexed_columns_remain_distinct():
    facts = fields('db.ReadTable("inventory"); for (int i = 0; i < count; i++) { db.GetValue(i, "sku"); db.GetValue(i, 2); }')
    assert [f["operation"] for f in facts] == ["reader_named_field", "reader_ordinal_field"]
    assert [f["inputs"] for f in facts] == [{"table": "inventory", "column": "sku"}, {"table": "inventory", "column": "2"}]
    assert "unresolved" in render(facts[1])


@pytest.mark.parametrize("expression, expected", [
    (r'root + "\\Google\\Chrome\\Profile 1\\History"', ("Chrome", "History")),
    ('@"C:\\data\\Microsoft\\Edge\\History"', ("Edge", "History")),
    ('"/data/Opera Software/Opera Stable/history"', ("Opera", "History")),
    ('alias', None),
    ('"/Microsoft/Edge/../Other/History"', None),
    ('GetPath("/Microsoft/Edge/History")', None),
    ('"/Microsoft/Edge/Google/Chrome/History"', None),
    ('"/notGoogle/Chrome/History"', None),
    ('prefix + "Google/Chrome/History"', None),
    ('"/Microsoft/Edge/History" + suffix', None),
    ('"/Microsoft/Edge/private-name"', None),
    ('other, "/Microsoft/Edge/History"', None),
])
def test_reader_origin_is_only_a_literal_in_the_constructor_argument(expression, expected):
    code = ('class Demo { void Test() { SQLite db = new SQLite(' + expression +
            '); db.ReadTable("inventory"); db.GetValue(i, 2); } }')
    fact, = candidates(code.encode())
    if expected is None:
        assert "reader_origin" not in fact
        assert "literal contains" not in render(fact)
    else:
        product, store = expected
        assert fact["reader_origin"] == {"product":product, "store":store}
        assert product in render(fact) and store in render(fact)
        assert "field name is unresolved" in render(fact)


@pytest.mark.parametrize("body", [
    'if (flag) db.ReadTable("inventory"); db.GetValue(i, 2);',
    'db.ReadTable("inventory"); db = another; db.GetValue(i, 2);',
    'db.ReadTable("inventory"); Reset(out db); db.GetValue(i, 2);',
    'db.ReadTable("inventory"); db.ReadTable(dynamicName); db.GetValue(i, 2);',
    'db.ReadTable("inventory"); other.GetValue(i, 2);',
    'db.ReadTable("inventory"); System.Action a = () => db.GetValue(i, 2);',
    'db.ReadTable("inventory"); db.GetValue(i, expression);',
    'db.ReadTable("inventory"); db.GetValue(row: i, column: 2);',
])
def test_ambiguous_or_unbound_reads_are_omitted(body):
    assert fields(body) == []


def test_inner_constructor_does_not_bind_outer_field_receiver():
    source = b'''class Demo {
      SQLite db;
      void Run() {
        System.Action task = () => { SQLite db = new SQLite("/Google/Chrome/History"); };
        db.ReadTable("inventory");
        db.GetValue(i, 2);
      }
    }'''
    assert candidates(source) == []


def test_error_in_sibling_method_preserves_only_local_reader_sites():
    code = b'''using System.Net;
class Example {
 void Broken() { int n = ; }
 void Intact() {
    SQLite db = new SQLite(path);
    db.ReadTable("inventory");
    db.GetValue(i, 2);
    WebClient client = new WebClient();
    client.UploadFile(address, path);
 }
}'''
    facts = candidates(code)
    assert [f["operation"] for f in facts] == ["reader_ordinal_field"]
    assert facts[0]["source_ranges"] == [(5, 5), (6, 6), (7, 7)]
    assert not candidates(code.replace(b"db.GetValue(i, 2);", b"db.GetValue(i, 2); int x = ;"))
    assert not candidates(code[:-1])


def test_web_field_requires_observed_source_and_exact_retained_claim():
    raw = fields('db.ReadTable("inventory"); db.GetValue(i, "internal_field");')[0]
    raw.pop("source_ranges")
    record = {"evidence_id": "ev_f", "sample_sha256": "a" * 64, "output_sha256": "b" * 64}
    fact = {**record, **raw, "ranges": [{"line": 2, "end_line": 2}], "backend": "static-operation-facts/6"}
    fid = "op_" + sha256(canonical(fact)).hexdigest()[:16]
    record.update(line_map={2: 'db.GetValue(i, "internal_field");'}, operation_facts=[{**fact, "fact_id": fid}])
    ref = {"evidence_id": "ev_f", "line": 2, "end_line": 2, "quote": record["line_map"][2]}
    claim = {"id": "C2", "text": render(fact), "evidence": [ref]}
    row, = reader_fields(record, {fid: "C2"}, {"C2": claim})
    assert row["claim"] == "C2" and row["column"] is None and not row["ordinal"]
    row, = reader_fields(record, {fid: "C2"}, {"C2": {**claim, "evidence": []}})
    assert row["claim"] is None
    assert reader_fields({**record, "line_map": {}}, {}, {}) == []


def test_only_the_field_used_by_the_next_call_receives_argument_evidence():
    source = b"""
    class Inventory {
      void Print() {
        SQLite db = new SQLite(path);
        db.ReadTable("inventory");
        string sku = db.GetValue(i, "sku");
        string label = db.GetValue(i, "title");
        string output = Format((object)Display(Encoding.UTF8.GetBytes(label)));
      }
    }
    """
    facts = candidates(source)
    use, = [f for f in facts if f["operation"] == "field_call_argument"]
    assert use["inputs"] == {"table": "inventory", "column": "title", "callee": "Display"}
    assert use["source_ranges"] == [(4, 4), (5, 5), (7, 7), (8, 8)]
    assert 'sole argument of the call named "Display"' in render(use)
    with pytest.raises(ValueError, match="Unverified"):
        render({**use, "binding": "unresolved"})


@pytest.mark.parametrize("usage", [
    "Display(Encoding.UTF8.GetBytes(other))",
    "Display(Encoding.UTF8.GetBytes(title), other)",
    "Display(Encoding.UTF8.GetBytes(other.title))",
    "Format(ref title, Display(Encoding.UTF8.GetBytes(title)))",
    "Format(title = other, Display(Encoding.UTF8.GetBytes(title)))",
    "Func(() => Display(Encoding.UTF8.GetBytes(title)))",
    "nameof(Display(Encoding.UTF8.GetBytes(title)))",
    '"Display(Encoding.UTF8.GetBytes(title))"',
    "other; title = other; var next = Display(Encoding.UTF8.GetBytes(title))",
])
def test_ambiguous_field_calls_do_not_become_argument_evidence(usage):
    body = 'db.ReadTable("items"); string title = db.GetValue(i, "title"); var result = ' + usage + ';'
    facts = candidates(("class Demo { void Run() { SQLite db = new SQLite(path); " + body + " } }").encode())
    assert any(f["operation"] == "reader_named_field" for f in facts)
    assert not any(f["operation"] == "field_call_argument" for f in facts)


def test_exact_argument_evidence_does_not_imply_helper_effect_or_verdict(tmp_path):
    from stealer_agent.grounding import validate_report
    from stealer_agent.operation_assertions import catalog
    from vm_tools.evidence import EvidenceStore
    from vm_tools.operation_facts import extract_operations

    digest = "a" * 64
    store = EvidenceStore(tmp_path)
    source = """class Example {
        void Show() {
            SQLite db = new SQLite(path);
            db.ReadTable("inventory");
            string label = db.GetValue(i, "title");
            var display = Decrypt(Encoding.UTF8.GetBytes(label));
        }
    }"""
    page = store.add(sample="demo.bin", sample_sha256=digest, tool="decompile_dotnet", backend="test", text=source)
    eid = page["evidence_id"]
    record = store.get(eid, digest)
    evidence = {eid: {**record, "operation_facts": extract_operations(record, extra_links=1)["facts"],
                      "line_map": {r["line"]: r["text"] for r in record["lines"]}}}
    entries, _ = catalog(evidence, digest)
    entry, = [row for row in entries if row["operation"] == "field_call_argument"]
    claim = {"id": "C1", "kind": "behavior", "text": entry["text"], "evidence": entry["evidence"],
             "value": "", "technique_id": ""}
    draft = {"verdict": "malicious", "claims": [claim], "verdict_claim_ids": ["C1"],
             "limitations": ["Static evidence only."]}
    checked = validate_report(draft, evidence, digest)
    assert checked["claims"] == [claim]
    assert checked["argument_context_claim_ids"] == ["C1"]
    assert checked["verdict"] == "inconclusive"

    from types import SimpleNamespace
    from stealer_agent.evidence_cards import finalize_claims

    def unexpected_synthesis(*args):
        pytest.fail("Argument-only evidence reached verdict synthesis")

    _, final = finalize_claims(evidence, digest, [claim], [claim], [], unexpected_synthesis,
                               SimpleNamespace(directory=tmp_path))
    assert final["claims"] == [claim]
    assert final["verdict"] == "inconclusive" and not final["verdict_claim_ids"]

    for change in ({"text": claim["text"] + " Decryption succeeded."},
                   {"text": claim["text"].replace("title", "sku")},
                   {"evidence": claim["evidence"][1:]}):
        altered = {**draft, "claims": [{**claim, **change}]}
        rejected, = validate_report(altered, evidence, digest)["rejected_claims"]
        assert "behavior_claims_crypto_without_api_in_quote" in rejected["reasons"]
    evidence[eid]["operation_facts"] = []
    assert not validate_report(draft, evidence, digest)["claims"]
