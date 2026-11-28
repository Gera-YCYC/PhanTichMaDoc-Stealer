"""Bound a transformed value to a specific writer call in one recovered Python module."""
import ast
from hashlib import sha256

from stealer_agent.journal import canonical
from .archive_link import assigned, name, writes
from .row_use import find_witness as row_witness
from .staging_link import find_witness as path_witness
from .syntax_context import reconstruct


def text_of_value(expr, known):
    """Copies, fixed slices and parameterless bytes.decode preserve value dependence."""
    if isinstance(expr, ast.Call):
        if (not isinstance(expr.func, ast.Attribute) or expr.func.attr != "decode"
                or expr.args or expr.keywords):
            return False
        expr = expr.func.value
    if isinstance(expr, ast.Subscript) and isinstance(expr.slice, ast.Slice):
        for part in (expr.slice.lower, expr.slice.upper, expr.slice.step):
            if isinstance(part, ast.UnaryOp) and isinstance(part.op, ast.USub):
                part = part.operand
            if part is not None and not (isinstance(part, ast.Constant) and type(part.value) is int):
                return False
        expr = expr.value
    return name(expr) in known


def transformed_return(helper, operation):
    if operation not in helper.body or not assigned(operation):
        return None
    known = {assigned(operation)}
    for stmt in helper.body[helper.body.index(operation) + 1:]:
        if isinstance(stmt, ast.Return):
            return stmt if stmt is helper.body[-1] and text_of_value(stmt.value, known) else None
        if not assigned(stmt) or not text_of_value(stmt.value, known):
            return None
        known.add(assigned(stmt))
    return None


def accumulator(producer, loop, use):
    if loop not in producer.body or len(loop.body) != 2 or loop.body[0] is not use or loop.orelse:
        return None
    append = loop.body[1]
    target = name(append.target) if isinstance(append, ast.AugAssign) else None
    if (not target or not isinstance(append.op, ast.Add) or not isinstance(append.value, ast.JoinedStr)
            or not assigned(use) or target == assigned(use) or writes(producer, target) != 2):
        return None
    # Require plain interpolation of the actual result. A literal bearing its
    # name or an expression overwritten before formatting does not qualify.
    if not any(isinstance(v, ast.FormattedValue) and name(v.value) == assigned(use)
               and v.format_spec is None and v.conversion == -1 for v in append.value.values):
        return None
    init = [s for s in producer.body[:producer.body.index(loop)] if assigned(s) == target]
    end = producer.body[-1]
    if (len(init) != 1 or not isinstance(init[0].value, ast.Constant) or type(init[0].value.value) is not str
            or not isinstance(end, ast.Return) or name(end.value) != target):
        return None
    return append, end


def writer_calls(body, produced, writer, content):
    """Compare actual parameter bindings at sibling call sites in the same loop."""
    parameter = [a.arg for a in writer.args.args]
    if content not in parameter:
        return []
    index = parameter.index(content)
    out = []
    for i, stmt in enumerate(body):
        call = getattr(stmt, "value", None)
        if (not isinstance(stmt, ast.Expr) or not isinstance(call, ast.Call) or name(call.func) != writer.name
                or len(call.args) != len(parameter) or call.keywords):
            continue
        value = name(call.args[index])
        if not value:
            continue
        before = body[:i]
        assignments = [s for s in before if assigned(s) == value]
        if (len(assignments) != 1 or not isinstance(assignments[0].value, ast.Call)
                or sum(writes(s, value) for s in before) != 1):
            continue
        definition = assignments[0]
        out.append((stmt, definition, definition is produced))
    return out


def find_witness(record, facts, visible, anchor):
    if record["tool"] not in {"decode_python_literals", "decompile_python"}:
        return None
    path = path_witness(record, facts, [anchor])
    if not path or path["roles"]["source_call"] != anchor:
        return None
    source, mapping = reconstruct(record)
    tree = ast.parse(source)
    nodes = list(ast.walk(tree))
    parents = {child: n for n in nodes for child in ast.iter_child_nodes(n)}
    statements = {n.lineno: n for n in nodes if isinstance(n, ast.stmt)}
    funcs = {f.name: f for f in tree.body if isinstance(f, ast.FunctionDef)}
    def statement(role, receipt):
        source_line = record["lines"][receipt["roles"][role] - 1]["source_line"]
        return statements.get(source_line)
    produced = statement("source_call", path)
    producer = funcs.get(name(produced.value.func))
    if not producer or producer.end_lineno - producer.lineno > 80:
        return None
    if any(isinstance(n, (ast.Yield, ast.YieldFrom, ast.Await, ast.AsyncFunctionDef)) for n in ast.walk(producer)):
        return None
    within = {i for n in range(producer.lineno, producer.end_lineno + 1) for i in mapping[n]}
    row = row_witness(record, facts, within)
    if not row:
        return None
    use = statement("argument", row)
    loop = statement("rows", row)
    helper = statement("parameter", row)
    op = statement("operation", row)
    if not isinstance(helper, ast.FunctionDef) or not isinstance(loop, ast.For):
        return None
    returned = transformed_return(helper, op)
    rendered = accumulator(producer, loop, use)
    if not returned or not rendered:
        return None
    append, end = rendered
    writer = statement("writer", path)
    output = statement("write", path)
    caller_loop = parents[produced]
    calls = writer_calls(caller_loop.body, produced, writer, name(output.value.args[0]))
    if not any(yes and stmt is statement("writer_call", path) for stmt, _, yes in calls):
        return None
    def line(stmt):
        return mapping[stmt.lineno][0]
    roles = {"operation": line(op), "transform_return": line(returned), "invocation": line(use),
             "format": line(append), "producer_return": line(end), "producer_call": anchor,
             "writer_call": path["roles"]["writer_call"], "write": line(output)}
    if not set(visible).intersection(within | set(roles.values()) | {path["roles"]["writer"]}):
        return None
    groups = [(op.lineno, returned.end_lineno), (use.lineno, append.end_lineno), (end.lineno, end.end_lineno),
              (produced.lineno, produced.end_lineno),
              (statement("writer_call", path).lineno, statement("writer_call", path).end_lineno),
              (writer.lineno, output.end_lineno)]
    spans = [[mapping[a][0], mapping[b][-1]] for a,b in groups]
    observed = [{"call": line(stmt), "definition": line(definition), "same_binding": same}
                for stmt, definition, same in calls]
    numbers = {n for a,b in spans for n in range(a,b+1)}
    numbers.update(n for item in observed for n in (item["call"], item["definition"]))
    rows = [[n, record["lines"][n-1]["text"]] for n in sorted(numbers)]
    if (any(b-a >= 40 for a,b in spans) or len(numbers) > 60 or len(observed) > 16
            or sum(len(s) for _,s in rows) > 7000):
        return None
    body = {k: record[k] for k in ("sample_sha256", "evidence_id", "output_sha256")}
    body.update(backend="static-processed-write/1", roles=roles, ranges=spans, calls=observed,
                row_id=row["proof_id"], path_id=path["proof_id"], rows_sha256=sha256(canonical(rows)).hexdigest())
    return {**body, "proof_id": "value_" + sha256(canonical(body)).hexdigest()[:16]}
