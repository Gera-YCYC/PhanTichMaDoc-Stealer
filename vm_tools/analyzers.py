"""Static feature extraction. Treat matching strings as candidates, not behaviors."""
from __future__ import annotations

import ast
import dis
import hashlib
import importlib.metadata
import ipaddress
import json
import math
import re
from collections import Counter
from .string_extractor import extract_strings


def identify(data: bytes, filename: str) -> tuple[str, str, list[str]]:
    result = {"sha256": hashlib.sha256(data).hexdigest(), "size_bytes": len(data),
              "entropy": round(-sum((n / len(data)) * math.log2(n / len(data))
                                    for n in Counter(data).values()), 4) if data else 0,
              "format": "unknown", "is_dotnet": False}
    backend = "stdlib-header-inspection"
    limitations = []
    if data.startswith(b"MZ"):
        import pefile
        backend = "pefile/" + importlib.metadata.version("pefile")
        with pefile.PE(data=data, fast_load=True) as pe:
            clr = pe.OPTIONAL_HEADER.DATA_DIRECTORY[14]
            result.update(format="PE", is_dotnet=bool(clr.VirtualAddress and clr.Size),
                          machine=hex(pe.FILE_HEADER.Machine),
                          sections=[{"name": s.Name.rstrip(b"\0").decode("ascii", "replace"),
                                     "size": s.SizeOfRawData} for s in pe.sections])
        if result["is_dotnet"]:
            result["format"] = "PE .NET"
    elif filename.lower().endswith(".py"):
        ast.parse(data.decode("utf-8-sig"))
        result["format"] = "Python source"
    elif filename.lower().endswith(".pyc"):
        result["format"] = "Python bytecode candidate"
        limitations.append("Bytecode version/decompiler must be checked separately")
    if b"MEI\x0c\x0b\x0a\x0b\x0e" in data:
        result["pyinstaller_cookie_present"] = True
        limitations.append("Cookie presence is a hint, not validated archive structure")
    return json.dumps(result, ensure_ascii=False, indent=2), backend, limitations


def strings(data: bytes) -> tuple[str, str, list[str]]:
    return extract_strings(data)


IOC_PATTERNS = {
    "url": re.compile(r"https?://[^\s\"'<>\\]{4,400}", re.I),
    "telegram_bot_token": re.compile(r"\b\d{8,12}:[A-Za-z0-9_-]{35}\b"),
    "ipv4": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
}


def extract_ioc(record: dict) -> tuple[str, str, list[str]]:
    entries, seen = [], set()
    for line in record["lines"]:
        for kind, pattern in IOC_PATTERNS.items():
            if kind == 'ipv4' and re.search(r'(?:Assembly(?:File|Informational)?Version|Version\s*=|v\d+\.\d+\.\d+)', line['text'], re.I):
                continue
            for match in pattern.finditer(line["text"]):
                value = match.group().rstrip(".,;)}]")
                if kind == "ipv4":
                    try:
                        ipaddress.ip_address(value)
                    except ValueError:
                        continue
                if (kind, value) in seen:
                    continue
                seen.add((kind, value))
                entries.append(json.dumps({"type": kind, "value": value,
                    "source_evidence_id": record["evidence_id"], "source_line": line["line"],
                    "classification": "candidate_not_confirmed_exfiltration"}, ensure_ascii=False))
                if len(entries) >= 300:
                    return "\n".join(entries), "ioc-regex/1", ["Capped at 300 candidates"]
    return "\n".join(entries) or "No IOC candidate found in this evidence record.", "ioc-regex/1", []


PYTHON_AST_BACKEND = "python-ast/4"


def return_shapes(tree: ast.Module):
    """Describe direct returns without copying names, literals, or comments."""
    for fn in tree.body:
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for statement in fn.body:
            if not isinstance(statement, ast.Return) or statement.value is None:
                continue
            expression = statement.value
            yield {"node": "Return", "source_line": statement.lineno,
                   "declaration": type(fn).__name__, "declaration_line": fn.lineno,
                   "expression": type(expression).__name__,
                   "meaning": "return_expression_syntax_only"}


def python_ast(data: bytes) -> tuple[str, str, list[str]]:
    source = data.decode("utf-8-sig")
    tree = ast.parse(source)
    rows = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.Call)):
            segment = ast.get_source_segment(source, node) or ast.unparse(node)
            rows.append({"source_line": node.lineno, "node": type(node).__name__,
                         "text": segment[:500], "meaning": "syntax_only_not_proven_behavior"})
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if any(p.search(node.value) for p in IOC_PATTERNS.values()) or any(
                    k in node.value.lower() for k in ("login data", "local state", "cookie", "token", "webhook")):
                rows.append({"source_line": node.lineno, "node": "String", "text": node.value[:500]})
        if len(rows) >= 500:
            break
    # Reserve the existing budget for call sites, imports and indicators first.
    if len(rows) < 500:
        for shape in return_shapes(tree):
            rows.append(shape)
            if len(rows) >= 500:
                break
    # Describe the whole module only for a small, closed grammar. A missing hit
    # in the feature list above is never sufficient to establish this property.
    if (0 < len(tree.body) <= 128 and len(data) <= 131072
            and not source.startswith("#!")
            and not any(re.match(r"^[ \t\f]*#.*?coding[:=]", s) for s in source.splitlines()[:2])
            and all(isinstance(s, ast.Assign) and len(s.targets) == 1
                    and isinstance(s.targets[0], ast.Name) and isinstance(s.value, ast.Constant)
                    and isinstance(s.value.value, str) for s in tree.body)):
        rows.append({"node":"LiteralAssignmentModule", "assignments":len(tree.body),
                     "ast_sha256":hashlib.sha256(ast.dump(tree, include_attributes=False).encode()).hexdigest(),
                     "scope":"Every module statement assigns a string constant to one name. No calls or imports."})
        proof = literal_instructions(data, tree)
        if proof:
            rows.append(proof)
    return "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) or "No selected AST features.", \
        PYTHON_AST_BACKEND, ["Static syntax features; does not prove reachability, execution, or malicious intent"]


def literal_instructions(data, tree):
    """Check the entire compiled module, including return, without evaluating any instruction."""
    try:
        code = compile(data, "<source>", "exec", dont_inherit=True, optimize=0)
    except (SyntaxError, ValueError):
        return None
    instructions = list(dis.get_instructions(code))
    ops = instructions
    names = [stmt.targets[0].id for stmt in tree.body]
    if code.co_flags or any(name.startswith("__") for name in names):
        return None
    if ops and ops[0].opname == "RESUME":
        ops = ops[1:]
    for i, stmt in enumerate(tree.body):
        pair = ops[2*i:2*i+2]
        if (len(pair) != 2 or pair[0].opname != "LOAD_CONST" or pair[0].argval != stmt.value.value
                or pair[1].opname != "STORE_NAME" or pair[1].argval != names[i]):
            return None
    tail = ops[2*len(names):]
    if [o.opname for o in tail] not in (["RETURN_CONST"], ["LOAD_CONST","RETURN_VALUE"]) or tail[0].argval is not None:
        return None
    return {"node":"LiteralStoreProgram", "bytes_compiled":len(data), "string_stores":len(names),
            "returns_none":True, "bytecode_sha256":hashlib.sha256(code.co_code).hexdigest(),
            "instruction_count":len(instructions),
            "opcode_counts":dict(Counter(instruction.opname for instruction in instructions))}
