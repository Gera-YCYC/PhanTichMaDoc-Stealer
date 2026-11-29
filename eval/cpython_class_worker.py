"""Guest-side measurement on the two hash-pinned PSF archives. Never imports the target modules."""
import ast
from collections import defaultdict
import dis
from hashlib import sha256
import importlib.util
import io
import json
import marshal
from pathlib import Path
import platform
import re
import subprocess
import sys
import tarfile
import types
import zipfile

from stealer_agent import bytecode_classes
import baseline_witness
from vm_tools.runner import bounded_process

PYCDAS = Path("/opt/stealer-lab/bin/pycdas")


def digest(data):
    return sha256(data).hexdigest()


def objects(code):
    yield code
    for child in code.co_consts:
        if isinstance(child, types.CodeType):
            yield from objects(child)


def matching_source(code, source):
    for opt in (0, 1, 2):
        compiled = compile(source, code.co_filename, "exec", dont_inherit=True, optimize=opt)
        if compiled == code and all(
            a.co_linetable == b.co_linetable and a.co_exceptiontable == b.co_exceptiontable
            for a,b in zip(objects(code), objects(compiled), strict=True)
        ):
            return opt
    raise ValueError("The guest compiler did not reproduce the shipped code and position tables")


def positions(node):
    return node.lineno, node.end_lineno, node.col_offset, node.end_col_offset


def base_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = base_name(node.value)
        if base is not None:
            return base + "." + node.attr
    return None


def oracle(tree, code):
    by_position = defaultdict(list)
    classes = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.ClassDef, ast.Call)):
            by_position[positions(node)].append(node)
        if isinstance(node, ast.ClassDef):
            classes.append(node)
    names = {c.name for c in classes}
    rows = {}
    for i, block in enumerate(objects(code)):
        for ins in dis.get_instructions(block):
            if ins.opname != "CALL":
                continue
            pos = tuple(ins.positions)
            matches = by_position.get(pos, [])
            expected = {"kind":"unresolved"}
            if len(matches) == 1:
                n = matches[0]
                if isinstance(n, ast.ClassDef):
                    expected = {"kind":"class", "name":n.name,
                                "base":base_name(n.bases[0]) if len(n.bases)==1 else None,
                                "bases":[base_name(b) for b in n.bases], "has_keywords":bool(n.keywords)}
                else:
                    expected = {"kind":"call", "class_spelling":isinstance(n.func, ast.Name) and n.func.id in names}
            rows[i,ins.offset] = {"block":i, "qualname":block.co_qualname, "offset":ins.offset,
                                  "position":list(pos), "expected":expected}
    return classes, rows


def bind_disassembly(lines, code):
    """pycdas prints nested code constants in preorder but each disassembly after its constants."""
    blocks = list(objects(code))
    stack, names, calls = {}, set(), {}
    current, count = None, 0
    for number, line in enumerate(lines, 1):
        s = line.lstrip()
        indent = len(line)-len(s)
        if not s:
            continue
        if current is not None and indent <= current[0]:
            current = None
        if s == "[Code]":
            if count == len(blocks):
                raise ValueError("Extra code block from pycdas")
            stack[indent] = count
            count += 1
        elif s.startswith("Qualified Name: "):
            idx = stack[indent-4]
            if s.removeprefix("Qualified Name: ") != blocks[idx].co_qualname or idx in names:
                raise ValueError("Code object names or order disagree")
            names.add(idx)
        elif s == "[Disassembly]":
            idx = stack[indent-4]
            if idx not in names:
                raise ValueError("Missing code object identity")
            current = indent, idx
        elif current is not None and (match := re.fullmatch(r"(\d+)\s+CALL\s+(\d+)\s*", s)):
            key = current[1], int(match[1])
            if key in calls:
                raise ValueError("Duplicate CALL offset")
            calls[key] = number
    if len(names) != len(blocks) or count != len(blocks):
        raise ValueError("Different number of disassembled code objects")
    return calls


def evaluate(module, pyc, source, oracle_python):
    if pyc[:4] != importlib.util.MAGIC_NUMBER:
        raise ValueError("Guest interpreter uses another bytecode magic")
    code = marshal.loads(pyc[16:])
    path = Path(module.rsplit("/",1)[-1]+".pyc").resolve()
    path.write_bytes(pyc)
    src = Path("release-source.txt")
    src.write_bytes(source)
    checked = subprocess.run([oracle_python, __file__, "--source-positions", str(path), str(src)],
                             capture_output=True, text=True, timeout=30)
    if checked.returncode:
        raise ValueError(checked.stderr.strip().splitlines()[-1][:220])
    reference = json.loads(checked.stdout)
    expected = {(row["block"],row["offset"]):row for row in reference["sites"]}
    raw = bounded_process([str(PYCDAS),str(path)], Path("work"), strict_stderr=True, memory_limit=True)
    if not raw.strip() or "UNKNOWN" in raw or "Unsupported opcode" in raw:
        raise ValueError("Disassembly rejected by the production diagnostic check")
    lines = raw.splitlines()
    located = bind_disassembly(lines, code)
    if located.keys() != expected.keys():
        raise ValueError(f"Different CALL locations: dis={len(expected)} pycdas={len(located)}")
    header = {"output":{"line_map":{1:lines[0]}}}
    for key, number in located.items():
        start, end = max(1,number-15), min(len(lines),number+15)
        card = {"tool":"disassemble_python","focus_lines":[number],
                "reference":{"evidence_id":"output","line":start,"quote":"\n".join(lines[start-1:end])}}
        old = baseline_witness.witness(card, header)
        new = bytecode_classes.witness(card, header)
        expected[key].update(line=number, baseline=old, candidate=new)
        if old is None and new is not None:
            expected[key]["window"] = {"first":start, "lines":lines[start-1:end]}
    return {"status":"ok", "optimization":reference["optimization"], "lines":len(lines), "output_sha256":digest(raw.encode()),
            "source_classes":reference["classes"],
            "blocks":len(list(objects(code))), "sites":list(expected.values())}


def main():
    plan_path = Path("cpython-class-sites-v1.json")
    plan = json.loads(plan_path.read_bytes())
    for a in plan["artifacts"].values():
        if digest(Path(a["name"]).read_bytes()) != a["sha256"]:
            raise ValueError("PSF artifact SHA-256 mismatch")
    routes = subprocess.check_output(["ip","route","show","default"]).decode().strip()
    vm = subprocess.check_output(["systemd-detect-virt","--vm"]).decode().strip()
    oracle_python = sys.argv[1] if len(sys.argv)==2 else sys.executable
    version = subprocess.check_output([oracle_python,"-c","import platform;print(platform.python_version())"],text=True).strip()
    if routes or vm != "vmware" or digest(PYCDAS.read_bytes()) != plan["pycdas_sha256"]:
        raise ValueError("VM isolation or pycdas identity differs")
    results = []
    with zipfile.ZipFile(plan["artifacts"]["binary"]["name"]) as dist, \
         zipfile.ZipFile(io.BytesIO(dist.read(plan["stdlib_zip"]))) as std, \
         tarfile.open(plan["artifacts"]["source"]["name"]) as sources:
        for module in plan["modules"]:
            row = {"module":module}
            try:
                pyc = std.read(module+".pyc")
                source = sources.extractfile("Python-"+plan["release"]+"/Lib/"+module+".py").read()
                row.update(pyc_sha256=digest(pyc), source_sha256=digest(source))
                row.update(evaluate(module, pyc, source, oracle_python))
            except (KeyError, ValueError, OSError, RuntimeError, TimeoutError, subprocess.TimeoutExpired) as exc:
                row.update(status="unscored",error=str(exc)[:240])
            results.append(row)
    print(json.dumps({"plan_sha256":digest(plan_path.read_bytes()),"worker_sha256":digest(Path(__file__).read_bytes()),
                      "witness_sha256":digest(Path(bytecode_classes.__file__).read_bytes()),
                      "baseline_sha256":digest(Path(baseline_witness.__file__).read_bytes()),
                      "pycdas_sha256":plan["pycdas_sha256"], "guest_python":platform.python_version(),
                      "reference_python":version, "vm":vm, "default_routes":routes, "modules":results}, separators=(",",":")))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--source-positions"]:
        data = Path(sys.argv[2]).read_bytes()
        if data[:4] != importlib.util.MAGIC_NUMBER:
            raise ValueError("Wrong CPython bytecode magic")
        target = marshal.loads(data[16:])
        src = Path(sys.argv[3]).read_bytes()
        opt = matching_source(target,src)
        classes, sites = oracle(ast.parse(src),target)
        print(json.dumps({"optimization":opt,"sites":list(sites.values()),
                          "classes":[{"name":c.name,"position":list(positions(c))} for c in classes]}))
    else:
        main()
