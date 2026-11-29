"""Collect in the isolated VM or recompute metrics offline from its published per-CALL observations."""
import argparse
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
from urllib.request import urlopen
import zipfile

from stealer_agent.journal import dump_json

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT/"eval/corpora/cpython-class-sites-v1.json"
PUBLIC = ROOT/"deliverables/real-demo-evidence/cpython-class-sites.json"
WORKER = Path(__file__).with_name("cpython_class_worker.py")
BASELINE = ROOT / "eval/reproductions/cpython-classes-v1/baseline_witness.py"


def fetch(cache, asset, release):
    dest = cache/asset["name"]
    if not dest.is_file():
        with urlopen(f"https://www.python.org/ftp/python/{release}/{dest.name}", timeout=45) as response:
            data = response.read(35_000_001)
        if sha256(data).hexdigest() != asset["sha256"]:
            raise ValueError("Downloaded PSF archive differs from the plan")
        cache.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=cache,delete=False) as file:
            file.write(data)
        Path(file.name).replace(dest)
    if sha256(dest.read_bytes()).hexdigest() != asset["sha256"]:
        raise ValueError("Cached PSF archive differs from the plan")
    return dest


def collect(oracle_python=None):
    from scripts.sync_vm import DEST, SSH
    plan = json.loads(PLAN.read_bytes())
    cache = ROOT/"private/clean-challenge"/("cpython-"+plan["release"])
    if sha256(BASELINE.read_bytes()).hexdigest() != plan["baseline_witness_sha256"]:
        raise ValueError("Baseline source hash differs from preregistration")
    files = [PLAN,WORKER,BASELINE,*(fetch(cache,a,plan["release"]) for a in plan["artifacts"].values())]
    payload = io.BytesIO()
    with zipfile.ZipFile(payload,"w") as z:
        for p in files:
            z.write(p,p.name)
    # The VM gets a temporary directory containing only the named clean release archives and measurement code.
    bootstrap = """import hashlib,io,json,sys,zipfile,tempfile,subprocess,os,tarfile
from pathlib import Path
with tempfile.TemporaryDirectory(prefix='cpython-sites-') as tmp, zipfile.ZipFile(io.BytesIO(sys.stdin.buffer.read())) as z:
    for name in sys.argv[2:]:
        (Path(tmp)/name).write_bytes(z.read(name))
    compiler = sys.argv[1]
    if not compiler:
        plan = json.loads((Path(tmp)/'cpython-class-sites-v1.json').read_bytes())
        asset = plan['artifacts']['source']
        archive = Path(tmp)/asset['name']
        if hashlib.sha256(archive.read_bytes()).hexdigest() != asset['sha256']:
            raise ValueError('Unexpected compiler source')
        with tarfile.open(archive) as source:
            source.extractall(tmp, filter='data')
        work = Path(tmp)/('Python-'+plan['release'])
        for cmd in (['./configure','--without-ensurepip','--disable-test-modules'],['make','-j2']):
            subprocess.run(cmd,cwd=work,stdout=subprocess.DEVNULL,check=True)
        compiler = str(work/'python')
    subprocess.run([sys.executable,'cpython_class_worker.py',compiler],cwd=tmp,
                   env={**os.environ,'PYTHONPATH':'/opt/stealer-lab'},check=True)
"""
    command = shlex.join(["python3","-c",bootstrap,oracle_python or "",*[p.name for p in files]])
    raw = subprocess.run(["ssh",*SSH,DEST,command],input=payload.getvalue(),capture_output=True,
                         timeout=180 if oracle_python else 1800)
    if raw.returncode:
        raise RuntimeError(raw.stderr.decode(errors="replace")[-2200:])
    return json.loads(raw.stdout)


def statistics(rows, arm):
    counts = Counter()
    for row in rows:
        oracle, witness = row["expected"], row[arm]
        kind = oracle["kind"]
        counts[kind] += 1
        if kind == "class":
            counts["recognized"] += bool(witness)
            bases = None if not witness else (witness["base_names"] if "base_names" in witness else [witness["base_name"]])
            exact = bool(witness and witness["class_name"] == oracle["name"] and bases == oracle["bases"])
            if not oracle["has_keywords"] and all(b is not None for b in oracle["bases"]):
                counts["comparable_bases"] += 1
                counts["exact_ordered"] += exact
            if oracle["base"] is not None:
                counts["single_named_base"] += 1
                counts["exact"] += exact
        elif kind == "call":
            counts["false_class"] += bool(witness)
            if oracle["class_spelling"]:
                counts["class_spelling"] += 1
                counts["false_class_spelling"] += bool(witness)
        elif kind == "unresolved":
            counts["unresolved_witness"] += bool(witness)
        else:
            raise ValueError("Unexpected oracle label")
    def metric(key, total):
        n,d = counts[key],counts[total]
        return {"count":n,"total":d,"rate":n/d if d else None}
    return {"sites":len(rows), "class_recall":metric("recognized","class"),
            "exact_base_recall":metric("exact","single_named_base"),"false_class_rate":metric("false_class","call"),
            "class_spelling_false_rate":metric("false_class_spelling","class_spelling"),
            "ordered_names":metric("exact_ordered","comparable_bases"),
            "unresolved":counts["unresolved"],"unresolved_with_witness":counts["unresolved_witness"]}


def paired(rows):
    return {arm:statistics(rows,arm) for arm in ("baseline","candidate")}


def score(receipt):
    plan = json.loads(PLAN.read_bytes())
    if (receipt["plan_sha256"] != sha256(PLAN.read_bytes()).hexdigest()
            or receipt["baseline_sha256"] != plan["baseline_witness_sha256"]
            or receipt["witness_sha256"] != sha256((ROOT/"stealer_agent/bytecode_classes.py").read_bytes()).hexdigest()
            or receipt["worker_sha256"] != sha256(WORKER.read_bytes()).hexdigest()
            or receipt["pycdas_sha256"] != plan["pycdas_sha256"] or receipt["vm"] != "vmware"
            or receipt["default_routes"] or [m["module"] for m in receipt["modules"]] != plan["modules"]):
        raise ValueError("Different corpus, tool, or VM conditions")
    all_rows, modules = [], []
    for m in receipt["modules"]:
        if m["status"] == "unscored" and m.get("error"):
            modules.append({k:m[k] for k in ("module","status","error")})
            continue
        if receipt["reference_python"] != plan["release"] or m["status"] != "ok" or not all(re.fullmatch(r"[0-9a-f]{64}",m[k])
                                           for k in ("pyc_sha256","source_sha256","output_sha256")):
            raise ValueError("Missing verified source or disassembly")
        rows = m["sites"]
        if len({(r["block"],r["offset"]) for r in rows}) != len(rows) or len({r["line"] for r in rows}) != len(rows):
            raise ValueError("Duplicate CALL")
        declarations = {(c["name"],tuple(c["position"])) for c in m["source_classes"]}
        mapped = set()
        for r in rows:
            line = r["line"]
            if not 1 <= line <= m["lines"] or not 0 <= r["block"] < m["blocks"] or r["offset"] < 0:
                raise ValueError("Invalid disassembly coordinate")
            if r["expected"]["kind"] == "class":
                where = (r["expected"]["name"],tuple(r["position"]))
                if where not in declarations:
                    raise ValueError("Declaration absent from release source")
                mapped.add(where)
            for w in filter(None,(r["baseline"],r["candidate"])):
                if not (1 <= w["first"] <= line == w["call"] < w["last"] <= m["lines"]):
                    raise ValueError("Invalid witness range")
            if bool(r.get("window")) != (r["baseline"] is None and r["candidate"] is not None):
                raise ValueError("Missing or extraneous development window")
            if window := r.get("window"):
                if window["first"] != max(1,line-15) or len(window["lines"]) != min(m["lines"],line+15)-window["first"]+1:
                    raise ValueError("Disassembly excerpt outside measured window")
        modules.append({"module":m["module"], "status":"ok", "source_classes":len(declarations),
                        "mapped_classes":len(mapped), **paired(rows)})
        all_rows.extend(rows)
    return {"modules":modules, "scored_modules":sum(m["status"]=="ok" for m in modules),
            "attempted_modules":len(modules), **paired(all_rows)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--verify-vm", action="store_true")
    parser.add_argument("--guest-python", help="Existing matching compiler in the VM; default builds the pinned release in a temporary directory")
    args = parser.parse_args()
    data = collect(args.guest_python) if args.collect else json.loads(PUBLIC.read_bytes())
    result = score(data)
    if args.verify_vm and collect(args.guest_python) != data:
        raise ValueError("Different result from the current VM")
    if args.collect:
        if PUBLIC.is_file() and json.loads(PUBLIC.read_bytes()) != data:
            raise ValueError("Refusing to replace an existing measurement")
        dump_json(PUBLIC,data)
    print(json.dumps(result,indent=2))
