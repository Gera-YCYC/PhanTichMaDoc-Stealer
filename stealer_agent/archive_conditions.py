"""Explain a conditional write before archiving using source-bound VM evidence."""
import ast
from hashlib import sha256

from .journal import canonical
from .operation_context import valid_operations
from .writer_destinations import MASKS, compare_calls, statement, writer_arguments


def complete_function(record, call):
    """Accept only a single complete callee recorded by the VM at this call site."""
    spans = {(link["ranges"][1]["line"], link["ranges"][1]["end_line"])
             for link in record.get("context_links", [])
             if link.get("call_line") == call and link.get("callee_complete") is True
             and len(link.get("ranges", [])) >= 2}
    if len(spans) != 1:
        return None
    start, end = spans.pop()
    if not 0 < start <= end < start + 40:
        return None
    rows = record["line_map"]
    lines = [rows.get(n) for n in range(start, end + 1)]
    if any(line is None or len(line) > 600 or any(mark in line for mark in MASKS) for line in lines):
        return None
    try:
        body = ast.parse("\n".join(lines)).body
    except (SyntaxError, ValueError, RecursionError):
        return None
    if len(body) != 1 or not isinstance(body[0], ast.FunctionDef) or body[0].decorator_list:
        return None
    expr = statement(rows.get(call))
    value = getattr(expr, "value", None)
    if not isinstance(value, ast.Call) or not isinstance(value.func, ast.Name) or value.func.id != body[0].name:
        return None
    return ast.increment_lineno(body[0], start - 1)


def non_null_branch(writer, sites):
    """The condition must guard the specific with-block and the value passed to write."""
    for branch in writer.body:
        if not isinstance(branch, ast.If) or not isinstance(branch.test, ast.Compare):
            continue
        test = branch.test
        if not (isinstance(test.left, ast.Name) and len(test.ops) == 1 and isinstance(test.ops[0], ast.IsNot)
                and isinstance(test.comparators[0], ast.Constant) and test.comparators[0].value is None):
            continue
        block = branch.body[0]
        if not (isinstance(block, ast.With) and len(block.body) == 1 and block.lineno == sites["open"]
                and block.body[0].lineno == sites["write"] and isinstance(block.body[0], ast.Expr)):
            continue
        call = block.body[0].value
        if (isinstance(call, ast.Call) and len(call.args) == 1 and isinstance(call.args[0], ast.Name)
                and call.args[0].id == test.left.id):
            return branch.lineno
    return None


def early_exits(producer, final):
    """Find explicit None returns in direct branches before the verified accumulator return."""
    last = producer.body[-1]
    if not isinstance(last, ast.Return) or last.lineno != final:
        return []
    exits = []
    for branch in producer.body[:-1]:
        if not isinstance(branch, ast.If) or len(branch.body) != 1:
            continue
        item = branch.body[0]
        if isinstance(item, ast.Return) and (item.value is None or
                isinstance(item.value, ast.Constant) and item.value.value is None):
            exits.append((branch.lineno, item.lineno))
    return exits


def write_conditions(record, path, flow):
    """path and flow are checked_path and checked_flow for this exact record."""
    if not path or not flow:
        return None
    sites = path["roles"]
    actual = next((item for item in writer_arguments(record, path, flow)
                   if item["call"] == sites["writer_call"] and item["definition"] == sites["source_call"]), None)
    if not actual:
        return None
    producer = complete_function(record, sites["source_call"])
    writer = complete_function(record, sites["writer_call"])
    if not producer or not writer or writer.lineno != sites["writer"]:
        return None
    guard = non_null_branch(writer, sites)
    final = flow["roles"]["producer_return"]
    exits = early_exits(producer, final)
    if guard is None or len(exits) != 1:
        return None
    test, early = exits[0]
    base = path["refs"][0]
    spans = [(producer.lineno, early), (final, final), (sites["source_call"], sites["source_call"]),
             (sites["writer_call"], sites["writer_call"]), (writer.lineno, sites["write"])]
    rows = record["line_map"]
    return {
        "method": "conditional-writer/1", "guard": guard, "test": test, "early_return": early,
        "final_return": final, "write": sites["write"], "source_call": sites["source_call"],
        "writer_call": sites["writer_call"], "flow_id": flow["refs"][0]["fact"],
        "rows_sha256": sha256(canonical([[n, rows[n]] for lo, hi in spans for n in range(lo, hi + 1)])).hexdigest(),
        "refs": [{**base, "line": lo, "end": hi} for lo, hi in spans],
    }


def describe(check):
    return (f"Nếu điều kiện dòng {check['test']} đúng, hàm trả về None ở dòng {check['early_return']}. "
            f"Kết quả từ dòng {check['source_call']} được truyền vào hàm ghi ở dòng {check['writer_call']}. "
            f"Điều kiện dòng {check['guard']} sẽ bỏ qua lệnh ghi dòng {check['write']} khi giá trị là None. "
            f"Nhánh trả kết quả ở dòng {check['final_return']} có thể đi tới lệnh ghi. "
            "Nội dung tệp lúc nén vẫn cần chứng cứ riêng.")


def archive_spans(record, path, flow, condition):
    """Return a bounded review request, never an automatic archive-membership decision."""
    sites = path["roles"]
    compare = compare_calls(record, path)
    if not condition or not compare or compare["unresolved_lines"] or any(
            item["same_basename"] for item in compare["calls"]):
        return None
    packer = complete_function(record, sites["archive_call"])
    if not packer or packer.lineno != sites["archive_helper"]:
        return None
    # Limit the prelude to local path construction. An earlier cleanup, dynamic
    # call or control transfer could break the proposed relationship.
    for stmt in packer.body:
        if stmt.lineno == sites["archive"]:
            break
        if (not isinstance(stmt, ast.Assign) or len(stmt.targets) != 1 or not isinstance(stmt.targets[0], ast.Name)
                or any(not isinstance(n, (ast.BinOp, ast.Add, ast.Constant, ast.Name, ast.Load))
                       for n in ast.walk(stmt.value))):
            return None
    else:
        return None
    facts = valid_operations(record)
    pack = next((f for f in facts if f["operation"] == "archive_create" and f["api"] == "shutil.make_archive"
                 and f["ranges"][-1]["line"] == sites["archive"] and len(f["ranges"]) == 2), None)
    if not pack or not any(f["operation"] == "file_write" and f["ranges"][-1]["line"] == sites["write"]
                           for f in facts):
        return None
    imp = pack["ranges"][0]
    return [(imp["line"], imp["end_line"]), (sites["root"], sites["root"]),
            (condition["refs"][0]["line"], flow["roles"]["producer_return"]),
            (sites["writer"], sites["write"]), (sites["iteration"], sites["archive_call"]),
            (packer.lineno, packer.end_lineno)]
