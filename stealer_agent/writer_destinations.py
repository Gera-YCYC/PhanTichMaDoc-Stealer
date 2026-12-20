"""Compare filename arguments of neighboring calls to a source-bound writer, without evaluating code."""

import ast
import re
from hashlib import sha256

from .journal import canonical

LITERAL = re.compile(r"[A-Za-z0-9_-]{1,64}", re.ASCII)
MASKS = ("[REDACTED", "__PRIVATE_", "[PRIVATE_", "__UNKNOWN", "[UNKNOWN")


def statement(text, header=False):
    if not text or len(text) > 600 or any(marker in text for marker in MASKS):
        return None
    try:
        nodes = ast.parse(text.strip() + (" pass" if header else "")).body
    except (SyntaxError, ValueError, RecursionError):
        return None
    return nodes[0] if len(nodes) == 1 else None


def filename_parameter(definition, opening):
    if (
        not isinstance(definition, ast.FunctionDef)
        or not isinstance(opening, ast.With)
        or len(opening.items) != 1
    ):
        return None
    call = opening.items[0].context_expr
    if (
        not isinstance(call, ast.Call)
        or not isinstance(call.func, ast.Name)
        or call.func.id != "open"
        or not call.args
    ):
        return None
    path = call.args[0]
    if (
        not isinstance(path, ast.BinOp)
        or not isinstance(path.op, ast.Add)
        or not isinstance(path.right, ast.JoinedStr)
    ):
        return None
    # Only .../<parameter> and .../<parameter>.extension with one fixed extension.
    parts = path.right.values
    if parts and isinstance(parts[-1], ast.Constant):
        if not isinstance(parts[-1].value, str) or not re.fullmatch(
            r"\.[A-Za-z0-9]{1,12}", parts[-1].value
        ):
            return None
        parts = parts[:-1]
    if (
        len(parts) < 2
        or not isinstance(parts[-2], ast.Constant)
        or not isinstance(parts[-2].value, str)
    ):
        return None
    field = parts[-1]
    if (
        not parts[-2].value.endswith(("/", "\\"))
        or not isinstance(field, ast.FormattedValue)
        or field.conversion != -1
        or field.format_spec is not None
        or not isinstance(field.value, ast.Name)
    ):
        return None
    names = [arg.arg for arg in definition.args.args]
    return names.index(field.value.id) if field.value.id in names else None


def call_literal(text, definition, slot):
    expr = statement(text)
    if not isinstance(expr, ast.Expr) or not isinstance(expr.value, ast.Call):
        return None
    call = expr.value
    if (
        not isinstance(call.func, ast.Name)
        or call.func.id != definition.name
        or call.keywords
        or len(call.args) != len(definition.args.args)
        or any(isinstance(a, ast.Starred) for a in call.args)
        or any(isinstance(node, ast.NamedExpr) for node in ast.walk(call))
    ):
        return None
    literal = call.args[slot]
    if (
        not isinstance(literal, ast.Constant)
        or not isinstance(literal.value, str)
        or not LITERAL.fullmatch(literal.value)
    ):
        return None
    return literal.value.casefold()


def compare_calls(record, path):
    """path comes from checked_path. No inference about filesystem identity or archive membership."""
    if (
        not path
        or path.get("relation") != "writer_path_beneath_archive_input"
        or not path.get("refs")
    ):
        return None
    ref = path["refs"][0]
    if (ref["eid"], ref["output_sha256"]) != (
        record["evidence_id"],
        record["output_sha256"],
    ):
        return None
    roles, rows = path["roles"], record["line_map"]
    first, stop = roles["writer_call"], roles["archive_call"]
    if not 1 < stop - first <= 48:
        return None
    definition = statement(rows.get(roles["writer"]), True)
    slot = filename_parameter(definition, statement(rows.get(roles["open"]), True))
    if slot is None or not (initial := call_literal(rows.get(first), definition, slot)):
        return None
    indent = re.match(r"^[ \t]*", rows[first])[0]
    calls, gaps = [], []
    for n in range(first + 1, stop):
        line = rows.get(n)
        if line is not None and (not line.strip() or line.lstrip().startswith("#")):
            continue
        # A gap may hide a new scope, a multi-line expression or a rebinding.
        # Only compare the contiguous prefix that can still be read as sibling calls.
        if (
            gaps
            or line is None
            or re.match(r"^[ \t]*", line)[0] != indent
            or not (value := call_literal(line, definition, slot))
        ):
            gaps.append(n)
            continue
        calls.append({"line": n, "same_basename": value == initial})
    if not calls and not gaps:
        return None
    numbers = sorted({roles["writer"], roles["open"], *range(first, stop + 1)})
    return {
        "method": "writer-basename/1",
        "evidence_id": ref["eid"],
        "output_sha256": ref["output_sha256"],
        "path_id": ref["fact"],
        "rows_sha256": sha256(
            canonical([[n, rows.get(n)] for n in numbers])
        ).hexdigest(),
        "definition": roles["writer"],
        "open": roles["open"],
        "first": first,
        "archive_call": stop,
        "argument_position": slot + 1,
        "calls": calls,
        "unresolved_lines": gaps,
    }


def writer_arguments(record, path, processed):
    """Name each writer's own local argument and output label from two checked VM proofs."""
    if not processed or not processed.get("calls"):
        return
    if processed["refs"][0]["eid"] != record["evidence_id"]:
        return
    sites = path["roles"]
    roles = processed["roles"]
    if (roles["producer_call"], roles["writer_call"], roles["write"]) != (
        sites["source_call"], sites["writer_call"], sites["write"]
    ):
        return
    rows = record["line_map"]
    writer = statement(rows.get(sites["writer"]), True)
    opening = statement(rows.get(sites["open"]), True)
    label_slot = filename_parameter(writer, opening)
    output = statement(rows.get(sites["write"]))
    if label_slot is None or not isinstance(output, ast.Expr) or not isinstance(output.value, ast.Call):
        return
    call = output.value
    if (not isinstance(call.func, ast.Attribute) or call.func.attr != "write"
            or not isinstance(call.func.value, ast.Name)
            or not isinstance(opening.items[0].optional_vars, ast.Name)
            or call.func.value.id != opening.items[0].optional_vars.id
            or len(call.args) != 1 or call.keywords or not isinstance(call.args[0], ast.Name)):
        return
    params = [arg.arg for arg in writer.args.args]
    if call.args[0].id not in params or not LITERAL.fullmatch(writer.name):
        return
    content_slot = params.index(call.args[0].id)
    if content_slot == label_slot:
        return
    for item in processed["calls"]:
        line, source = item["call"], item["definition"]
        if item["same_binding"] != (source == sites["source_call"]):
            continue
        assignment = statement(rows.get(source))
        if (not isinstance(assignment, ast.Assign) or len(assignment.targets) != 1
                or not isinstance(assignment.targets[0], ast.Name) or not isinstance(assignment.value, ast.Call)):
            continue
        name = assignment.targets[0].id
        if not LITERAL.fullmatch(name) or not call_literal(rows.get(line), writer, label_slot):
            continue
        # call_literal has checked the callee, exact arity and positional arguments.
        args = statement(rows[line]).value.args
        if isinstance(args[content_slot], ast.Name) and args[content_slot].id == name:
            yield {"local": name, "writer": writer.name, "label": args[label_slot].value,
                   "definition": source, "call": line}
