import ast
from copy import deepcopy
from hashlib import sha256

import pytest

from stealer_agent.journal import canonical
from stealer_agent.result_evidence import checked_flow
from vm_tools.result_flow import accumulator, transformed_return, writer_calls


@pytest.mark.parametrize("tail, kept", [
    ("copy = value[:-2].decode()\n    return copy", True),
    ("value = other\n    return value", False),
    ("return unrelated", False),
    ("return arbitrary(value)", False),
])
def test_transform_needs_a_local_return_of_the_result(tail, kept):
    fn = ast.parse("def inspect(data):\n    value = transform(data)\n    " + tail).body[0]
    assert bool(transformed_return(fn, fn.body[0])) == kept


@pytest.mark.parametrize("template, tail, kept", [
    ('f"{measurement}"', "", True), ('f"{other}"', "", False), ('"measurement"', "", False),
    ('f"{measurement}"', '    report = "reset"\n', False),
])
def test_accumulator_checks_interpolation_and_return(template, tail, kept):
    fn = ast.parse('def collect(rows):\n    report = ""\n    for row in rows:\n'
                   '        measurement = convert(row)\n        report += ' + template + '\n' +
                   tail + '    return report').body[0]
    loop = fn.body[1]
    assert bool(accumulator(fn, loop, loop.body[0])) == kept


def test_comparison_uses_the_argument_position_and_call_instance():
    writer, caller = ast.parse("def store(path, content):\n    pass\n"
        "def main():\n    selected = build()\n    sibling = build()\n"
        "    store(sibling, selected)\n    store(selected, sibling)").body
    bindings = writer_calls(caller.body, caller.body[0], writer, "content")
    assert [(use.lineno, definition.lineno, same) for use, definition, same in bindings] == [
        (6, 4, True), (7, 5, False)]


def test_source_hash_and_both_parent_certificates_are_required():
    rec = {"sample_sha256":"a"*64, "output_sha256":"b"*64, "evidence_id":"ev_test",
           "tool":"decompile_python", "line_map":{i:"pass" for i in range(1,15)}}
    roles = dict(zip(("operation","transform_return","invocation","format","producer_return","producer_call",
                      "writer_call","write"), range(1,9)))
    ranges = [[1,2],[3,4],[5,5],[6,6],[7,7],[8,8]]
    body = {k:rec[k] for k in ("evidence_id","output_sha256","sample_sha256")}
    body.update(backend="static-processed-write/1", roles=roles, ranges=ranges,
                calls=[{"call":7,"definition":6,"same_binding":True}], row_id="arg_1", path_id="stage_2",
                rows_sha256=sha256(canonical([[n,"pass"] for n in range(1,9)])).hexdigest())
    rec["result_flow"] = {**body, "proof_id":"value_"+sha256(canonical(body)).hexdigest()[:16]}
    arg = {"refs":[{"fact":"arg_1"}],"roles":{"operation":1,"argument":3},"column":"reading"}
    path = {"refs":[{"fact":"stage_2"}],"roles":{"source_call":6,"writer_call":7,"write":8}}
    assert checked_flow(rec, arg, path)["roles"] == roles
    assert checked_flow(rec, {**arg, "refs":[{"fact":"arg_2"}]}, path) is None
    changed = deepcopy(rec)
    changed["line_map"][4] = "changed"
    assert checked_flow(changed, arg, path) is None
    assert checked_flow(rec, None, path) is None


def test_conditional_reassignment_leaves_the_consumer_unresolved():
    writer, caller = ast.parse(
        "def store(content): pass\n"
        "def main():\n    selected = build()\n    if flag:\n        selected = replacement()\n"
        "    store(selected)\n"
    ).body
    assert writer_calls(caller.body, caller.body[0], writer, "content") == []


def test_writer_arguments_are_specific_to_each_checked_call():
    from stealer_agent.flow_review import writer_proposals

    rows = {
        1: "def store(group, title, content):",
        2: '    with open(base + f"/{group}/{title}.txt", "w") as stream:',
        3: "        stream.write(content)",
        8: "first = notes()",
        9: "second = agenda()",
        10: 'store(group, "meeting", first)',
        11: 'store(group, "draft", second)',
    }
    record = {"evidence_id": "local", "line_map": rows}
    path = {"roles": {"writer": 1, "open": 2, "write": 3, "source_call": 8, "writer_call": 10}}
    processed = {"roles": {"producer_call": 8, "writer_call": 10, "write": 3},
                 "refs": [{"eid": "local"}],
                 "calls": [{"definition": 8, "call": 10, "same_binding": True},
                           {"definition": 9, "call": 11, "same_binding": False}]}

    def items():
        return list(writer_proposals(record, path, processed))

    first, second = items()
    assert "first" in first["text"] and '"meeting"' in first["text"] and "draft" not in first["text"]
    assert "second" in second["text"] and '"draft"' in second["text"] and "first" not in second["text"]
    assert [r["line"] for r in second["evidence"]] == [1, 9, 11]
    for changed in ['store(group, "draft", first)', 'store(group, title, second)',
                    'store(group, "[REDACTED]", second)', 'other(group, "draft", second)']:
        rows[11] = changed
        assert items() == [first]
    processed["refs"][0]["eid"] = "different"
    assert items() == []
    processed["refs"][0]["eid"] = "local"
    rows[3] = "other.write(content)"
    assert items() == []
