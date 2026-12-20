"""Use a VM whole-module observation as a constraint on SLM interpretations."""
import json
import re


def literal_scope(evidence, sample_sha256):
    if not isinstance(sample_sha256, str) or not re.fullmatch("[a-f0-9]{64}", sample_sha256):
        return None
    for eid, obs in evidence.items():
        if (obs.get("tool") != "python_ast" or obs.get("backend") not in {"python-ast/2", "python-ast/3", "python-ast/4"}
                or obs.get("status") != "ok" or obs.get("sample_sha256") != sample_sha256):
            continue
        for number, text in obs.get("line_map", {}).items():
            if '"LiteralAssignmentModule"' not in text:
                continue
            try:
                row = json.loads(text)
            except ValueError:
                continue
            if (isinstance(row, dict) and row.get("node") == "LiteralAssignmentModule"
                    and type(row.get("assignments")) is int and 0 < row["assignments"] <= 128
                    and isinstance(row.get("ast_sha256"), str) and re.fullmatch("[a-f0-9]{64}", row["ast_sha256"])):
                return {"evidence_id":eid, "line":number, "assignments":row["assignments"],
                        "ast_sha256":row["ast_sha256"], "sample_sha256":sample_sha256,
                        "output_sha256":obs["output_sha256"]}
    return None


def scope_note(scope):
    return (f"The VM parsed this entire Python module. All {scope['assignments']} statements are simple "
            "assignments of string literals to names. There are no calls or imports. Distinguish literal "
            "data from operations performed by the code. Use the claim's own quotes for any positive finding.")


def literal_citations_only(claim, evidence):
    """Check the complete cited AST rows, including ranges, after normal source validation."""
    found_string = False
    for ref in claim["evidence"]:
        source = evidence[ref["evidence_id"]]
        if source["tool"] in {"strings", "extract_ioc"}:
            continue
        if source["tool"] != "python_ast":
            return False
        for number in range(ref["line"], ref.get("end_line", ref["line"]) + 1):
            try:
                row = json.loads(source["line_map"][number])
            except (KeyError, ValueError):
                return False
            if not isinstance(row, dict) or row.get("node") != "String":
                return False
            found_string = True
    return found_string


def review_empty_module(scope, evidence, call_model, journal):
    """Recover one structural observation when the open-ended model report is empty."""
    eid, number = scope["evidence_id"], scope["line"]
    text = evidence[eid]["line_map"][number]
    lines = [{"line": number, "text": text}]
    schema = {"type":"object", "additionalProperties":False, "required":["operation", "count", "line"],
              "properties":{"operation":{"enum":["constant_assignment", "function_call", "undetermined"]},
                            "count":{"type":"integer", "minimum":0, "maximum":128},
                            "line":{"type":"integer", "minimum":0, "maximum":16000}}}
    answer = call_model([
        {"role":"system", "content":"Read the single VM record. Return JSON with operation, count, line. "
         "Use constant_assignment for assignments of literal constants, function_call for calls, "
         "or undetermined if the record cannot establish the operation. Copy the number of statements "
         "from the record and its evidence_line. Use zero for missing numbers. Do not infer a verdict."},
        {"role":"user", "content":json.dumps({"evidence_line":number, "record":json.loads(text)})}],
        schema, "module_structure_review",
        [{"evidence_id":eid, "tool":"python_ast", "status":"ok", "lines":lines}])
    ok = (answer == {"operation":"constant_assignment", "count":scope["assignments"], "line":number}
          and type(answer["count"]) is int and type(answer["line"]) is int)
    journal.append("module_structure_review", source=scope, response=answer, supported=ok)
    if ok:
        return {"id":"C1", "kind":"observation", "value":"", "technique_id":"",
                "text":f"The Python module contains {scope['assignments']} simple string-constant assignments.",
                "evidence":[{"evidence_id":eid, "line":number, "end_line":number, "quote":text}]}
