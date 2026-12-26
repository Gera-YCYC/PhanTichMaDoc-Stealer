"""Detect a file-type assertion that conflicts with an observed archive root expression."""
import ast
import re

from .archive_order import directory_operand, invocation
from .operation_context import valid_operations
from .writer_destinations import statement


REASON = "unverified_file_type_at_archive_root"
FILE_ASSERTION = re.compile(
    r"""^\s*(?:(?:the )?(?:code|script|sample|program|function|it)\s+)?"""
    r"""(?:(?:attempts?|tries|try)\s+to\s+)?(?:deletes?|removes?|unlinks?)\s+"""
    r"""(?:(?:a|the)\s+)?file\s+(?:(?:called|named)\s+)?"""
    r"""['"\x60]([^'"\x60/\\\r\n]{1,128})['"\x60](?=\s|[.,;]|$)""", re.I
)


def operand(expr):
    if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
        return None, expr.value
    return directory_operand(expr)


def archive_roots(record):
    for fact in valid_operations(record):
        if fact["operation"] != "archive_create" or fact.get("api") != "shutil.make_archive":
            continue
        site = fact["ranges"][-1]
        if site["line"] != site["end_line"]:
            continue
        call = invocation(statement(record["line_map"][site["line"]]), "shutil", "make_archive")
        if not call or len(call.args) < 3:
            continue
        root = call.args[2]
        path = operand(root)
        if path and ast.unparse(root) == fact.get("inputs", {}).get("root_directory_expression"):
            yield site["line"], path


def file_type_conflict(claim, evidence, sample_sha256):
    """Compare syntax in a single VM output. Never infer path identity or successful deletion."""
    if claim["kind"] not in {"behavior", "observation"}:
        return None
    match = FILE_ASSERTION.match(claim["text"])
    if not match:
        return None
    targets = {}
    for ref in claim["evidence"]:
        eid = ref["evidence_id"]
        record = evidence.get(eid, {})
        if (record.get("status") != "ok" or record.get("evidence_id") != eid
                or record.get("sample_sha256") != sample_sha256 or not record.get("output_sha256")
                or record.get("tool") not in {"decode_python_literals", "decompile_python"}):
            continue
        for index, text in enumerate(ref["quote"].splitlines(), ref["line"]):
            if index > ref.get("end_line", ref["line"]) or record["line_map"].get(index) != text:
                continue
            node = statement(text)
            call = invocation(node, "os", "remove") or invocation(node, "os", "unlink")
            if not call or len(call.args) != 1:
                continue
            target = operand(call.args[0])
            if target and target[0] and not re.search(r"[/\\]", target[1]):
                continue
            if target and re.split(r"[/\\]", target[1])[-1] == match[1]:
                targets[eid, index] = target
    if len(targets) != 1:
        return None
    (eid, remove_line), target = next(iter(targets.items()))
    for archive_line, root in archive_roots(evidence[eid]):
        if root == target and archive_line != remove_line:
            return {"evidence_id": eid, "remove_line": remove_line, "archive_line": archive_line}
    return None


def explanation(conflict):
    return (f"Dòng {conflict['remove_line']} cho thấy lời gọi thử xóa. Dòng {conflict['archive_line']} "
            "dùng cùng biểu thức làm thư mục đầu vào khi nén. Chưa đủ căn cứ để gọi đối tượng là tệp.")
