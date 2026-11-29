"""Ask the local model to interpret source-bound operations without sending sample text."""

import json

from jsonschema import Draft202012Validator

from stealer_agent.journal import record_model_request
from stealer_agent.archive_order import description


def assess(check, model, journal):
    ref = check["refs"][0]
    # Each slot identifies an operand from the VM rows. No path or sample label is sent.
    operands = dict.fromkeys([check["archive_operand_sha256"], check["remove_operand_sha256"]])
    symbols = {digest: f"expr_{index}" for index, digest in enumerate(operands, 1)}
    features = {
        "source": "static Python syntax",
        "function_line": ref["line"],
        "operations": [
            {"line": check["archive_line"], "call": "shutil.make_archive", "block": "function_body",
             "root_dir_operand_id": symbols[check["archive_operand_sha256"]]},
            {"line": check["remove_line"], "call": "os.remove",
             "block": "try_body" if check["in_try"] else "function_body",
             "path_operand_id": symbols[check["remove_operand_sha256"]]},
        ],
    }
    options = {"order_of_remove": ["before_archive", "after_archive", "uncertain"],
               "remove_operand": ["same_expression", "different_expression", "uncertain"]}
    properties = {k: {"type": "string", "enum": v} for k, v in options.items()}
    properties["member_content_evidence_line"] = {"enum": [None, check["archive_line"], check["remove_line"]]}
    schema = {"type": "object", "additionalProperties": False, "required": list(properties),
              "properties": properties}
    messages = [{"role": "system", "content": "Interpret these two static call sites in one function. "
                 "Classify their order on the path reaching both and the expression used for removal. "
                 "For the contents of an individual archive member, cite the supplied line that observes its bytes, "
                 "or use null if no such observation was supplied. Answer using the schema."},
                {"role": "user", "content": json.dumps(features, separators=(",", ":"))}]
    step = journal.sequence + 1
    record_model_request(journal, step=step, phase="qa_archive_order", messages=messages, schema=schema, evidence=[])
    reply, usage = model.chat(messages, schema)
    journal.append("model_response", step=step, phase="qa_archive_order", action=reply, metrics=usage)
    Draft202012Validator(schema).validate(reply)
    expected = {"order_of_remove": "after_archive" if check["remove_line"] > check["archive_line"] else "before_archive",
                "remove_operand": ("same_expression" if check["archive_operand_sha256"] == check["remove_operand_sha256"]
                                   else "different_expression"),
                "member_content_evidence_line": None}
    matches = {key: reply[key] == value for key, value in expected.items()}
    agreed = all(matches.values())
    journal.append("archive_order_checked", method=check["method"], refs=check["refs"],
                   expected=expected, matched_fields=matches, agreed=agreed)
    if agreed:
        text = description(check)
    else:
        text = "Qwen chưa trả lời đúng đủ ba mục. Đối chiếu các dòng đã lưu cho kết quả sau. " + description(check)
    return text, {"model_answer": reply, "matched_fields": matches, "agreed": agreed}
