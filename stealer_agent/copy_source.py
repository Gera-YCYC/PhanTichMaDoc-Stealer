"""Check explicit source filenames against the Python statements being cited."""
import ast
import re
from textwrap import dedent


REASON = "copy_source_name_mismatch"
NOTE = "Tên được nêu là biến nguồn và trùng tên đích. Đường dẫn gán cho biến có tên tệp khác."
CLAIM = re.compile(
    r"""^\s*(?:the (?:code|script|program|sample) )?cop(?:ies|ied) (?:a |the )?file """
    r"""(?:named|called) ['"]([a-z_]\w{0,127})['"] (?:to|into)\b""", re.I
)
COPY = re.compile(r"^\s*shutil\.(?:copy|copy2|copyfile)\s*\(")


def filename(expr):
    """Return a literal last path component, even with a dynamic directory."""
    if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
        return re.split(r"[/\\]", expr.value)[-1]
    if isinstance(expr, ast.JoinedStr) and expr.values:
        tail = expr.values[-1]
    elif isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add):
        tail = expr.right
    else:
        return None
    if isinstance(tail, ast.Constant) and isinstance(tail.value, str) and re.search(r"[/\\]", tail.value):
        return filename(tail)
    return None


def contradicts_copy_source(claim):
    """Withhold only a direct contradiction in one citation, never infer a missing name."""
    if claim["kind"] not in {"behavior", "observation"}:
        return False
    match = CLAIM.match(claim["text"])
    if not match:
        return False
    name = match[1]
    # A decompiled excerpt can end in the middle of the next statement.
    # Parse only through the copy call, preserving indentation and scope.
    prefixes = []
    for ref in claim["evidence"]:
        lines = ref["quote"].splitlines()
        for index, line in enumerate(lines):
            if COPY.match(line):
                prefixes.append("\n".join(lines[:index + 1]))
                if len(prefixes) > 1:
                    return False
    if not prefixes or len(prefixes[0]) > 4096:
        return False
    try:
        body = ast.parse(dedent(prefixes[0])).body
    except (SyntaxError, ValueError, RecursionError):
        return False
    if body and isinstance(body[-1], (ast.FunctionDef, ast.AsyncFunctionDef)):
        body = body[-1].body
    if not body or not isinstance(body[-1], ast.Expr) or not isinstance(body[-1].value, ast.Call):
        return False
    call = body[-1].value
    if (not isinstance(call.func, ast.Attribute) or not isinstance(call.func.value, ast.Name)
            or call.func.value.id != "shutil" or call.func.attr not in {"copy", "copy2", "copyfile"}
            or len(call.args) < 2 or not isinstance(call.args[0], ast.Name) or call.args[0].id != name
            or filename(call.args[1]) != name):
        return False
    original = None
    for stmt in body[:-1]:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            if stmt.targets[0].id == name:
                original = filename(stmt.value)
                continue
        if any(isinstance(n, ast.Name) and n.id == name and isinstance(n.ctx, (ast.Store, ast.Del))
               for n in ast.walk(stmt)):
            return False
    return bool(original and original.casefold() != name.casefold())
