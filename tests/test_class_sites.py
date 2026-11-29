import json
import pytest

from eval.cpython_class_study import PUBLIC
from eval.model_identity import argument_origin
from stealer_agent.bytecode_classes import agree, witness
from stealer_agent.class_projection import project


def test_new_builder_ranges_on_shipped_bytecode():
    sites = json.loads(PUBLIC.read_bytes())
    seen_counts = set()
    for module in sites["modules"]:
        for row in module["sites"]:
            if "window" not in row:
                continue
            first, lines = row["window"]["first"],row["window"]["lines"]
            ref = {"line":first,"evidence_id":"entry","quote":"\n".join(lines)}
            card = {"tool":"disassemble_python","focus_lines":[row["line"]],"reference":ref}
            header = {"entry":{"line_map":{1:"entry.pyc (Python 3.12)"}}}
            fact = witness(card,header)
            assert fact == row["candidate"]
            seen_counts.add(len(fact["base_names"]))
            answer = {"relation":"class_definition","class_name":row["expected"]["name"],"base_names":row["expected"]["bases"]}
            assert agree(answer,fact)
            assert not agree({**answer,"base_names":list(reversed(answer["base_names"])) or ["object"]},fact)
            src = [{"line":i,"text":line} for i,line in enumerate(lines,first)]
            payload, selected = project(src,fact["first"],fact["last"],"K1",row["line"],"measured_call_offset")
            assert "base_names" not in payload and selected[0]["line"] == fact["first"]
            with pytest.raises(ValueError):
                project(selected[:-1],fact["first"],fact["last"],"K1",row["line"],"measured_call_offset")
            shifted = list(lines)
            shifted[row["line"]-first] = shifted[row["line"]-first].rstrip()[:-1] + "9"
            ref["quote"] = "\n".join(shifted)
            assert witness(card,header) is None
    assert seen_counts == {0,2,3}


def test_audit_distinguishes_controller_fields_from_changed_model_arguments():
    before = {"sample":"case.bin","query":" word ","page":1}
    after = {"sample":"original.bin","query":"word","page":True,"verify_staging":True}
    change = argument_origin(before,after,"case.bin","original.bin","search_evidence")
    assert change["sample_alias_resolved"] and change["query_trimmed"]
    assert change["added_by_controller"] == ["verify_staging"]
    assert change["changed_or_missing"] == ["page"]
