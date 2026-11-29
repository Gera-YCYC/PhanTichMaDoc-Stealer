"""Read the order and path operands of adjacent statements in a verified archive helper."""

import ast
from hashlib import sha256

from .journal import canonical
from .writer_destinations import MASKS


def invocation(statement, module, member):
    if not isinstance(statement, ast.Expr):
        return None
    call = statement.value
    if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
            and call.func.attr == member and isinstance(call.func.value, ast.Name)
            and call.func.value.id == module and not call.keywords):
        return call
    return None


def directory_operand(expr):
    if (isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add)
            and isinstance(expr.left, ast.Name) and isinstance(expr.right, ast.Constant)
            and isinstance(expr.right.value, str)):
        return expr.left.id, expr.right.value
    return None


def archive_cleanup(record, path):
    """Require a contiguous, complete top-level def and two ordered sibling statements.

    path is the result of checked_path for this record. Report syntax only.
    A target spelled os.remove does not prove an OS event or filesystem identity.
    """
    base = path["refs"][0]
    if ((base["eid"], base["output_sha256"]) != (record["evidence_id"], record["output_sha256"])
            or path["relation"] != "writer_path_beneath_archive_input"):
        return None
    start = path["roles"]["archive_helper"]
    lines = record["line_map"]
    source = []
    for n in range(start, start + 80):
        line = lines.get(n)
        if line is None or len(line) > 600 or any(m in line for m in MASKS):
            return None
        if n > start and line.strip() and not line.lstrip().startswith("#") and not line[0].isspace():
            break
        source.append(line)
    else:
        return None
    try:
        body = ast.parse("\n".join(source)).body
    except (ValueError, SyntaxError, RecursionError):
        return None
    if len(body) != 1 or not isinstance(body[0], ast.FunctionDef):
        return None
    statements = body[0].body
    index = next((i for i, stmt in enumerate(statements)
                  if start + stmt.lineno - 1 == path["roles"]["archive"]), None)
    if index is None:
        return None
    archive_stmt = statements[index]
    pack = invocation(archive_stmt, "shutil", "make_archive")
    if not pack or len(pack.args) != 3 or archive_stmt.lineno != archive_stmt.end_lineno:
        return None
    archive_operand = directory_operand(pack.args[2])
    if archive_operand is None:
        return None
    for neighbor in (index + 1, index - 1):
        if not 0 <= neighbor < len(statements):
            continue
        adjacent = statements[neighbor]
        remove_stmt = adjacent.body[0] if isinstance(adjacent, ast.Try) else adjacent
        remove = invocation(remove_stmt, "os", "remove")
        if (not remove or len(remove.args) != 1 or remove_stmt.lineno != remove_stmt.end_lineno
                or archive_stmt.lineno == remove_stmt.lineno):
            continue
        remove_operand = directory_operand(remove.args[0])
        if remove_operand is None:
            continue
        refs = [{**base, "line": start + n - 1, "end": start + n - 1}
                for n in sorted({body[0].lineno, archive_stmt.lineno, adjacent.lineno, remove_stmt.lineno})]
        return {"method": "archive-cleanup-order/1",
                "archive_operand_sha256": sha256(canonical(archive_operand)).hexdigest(),
                "remove_operand_sha256": sha256(canonical(remove_operand)).hexdigest(),
                "archive_line": start + archive_stmt.lineno - 1,
                "remove_line": start + remove_stmt.lineno - 1, "in_try": isinstance(adjacent, ast.Try),
                "refs": refs}
    return None


def description(check):
    order = "sau" if check["remove_line"] > check["archive_line"] else "trước"
    operand = ("cùng biểu thức" if check["archive_operand_sha256"] == check["remove_operand_sha256"]
               else "biểu thức khác")
    return (f"Trên nhánh đi qua cả hai lời gọi, os.remove ở dòng {check['remove_line']} nằm {order} "
            f"lệnh nén ở dòng {check['archive_line']}. Đối số xóa và thư mục đầu vào của lệnh nén dùng {operand}. "
            "Sự tồn tại và nội dung của từng tệp lúc nén còn bỏ ngỏ.")
