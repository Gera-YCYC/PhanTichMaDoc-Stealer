"""Run inside the isolated VM. Compare two selectors over immutable evidence, returning coordinates only."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from stealer_agent.journal import canonical
from vm_tools.code_search import FEATURES, VERSION, load_model, select_contexts
from vm_tools.runner import bounded_process


LAB = Path("/opt/stealer-lab")


def intervals(numbers):
    spans = []
    for n in sorted(set(numbers)):
        if spans and n == spans[-1][1] + 1:
            spans[-1][1] = n
        else:
            spans.append([n, n])
    return spans


def select(record, query, model, options, folder):
    rows, groups, count = select_contexts(record, query, model, max_contexts=2)
    anchors = [g["anchor_line"] for g in groups]
    visible = {row["line"]: row for row in rows}
    if anchors:
        request = {"record": record, "anchors": anchors, "visible_lines": sorted(visible), **options}
        path = folder / "context.json"
        path.write_bytes(canonical(request))
        context = json.loads(bounded_process(
            [sys.executable, "-m", "vm_tools.context_worker", str(path)], folder,
            timeout=20, max_bytes=100_000, strict_stderr=True, memory_limit=True,
        ))
        if context.get("operation_status", {}).get("status") == "unavailable":
            raise ValueError("Context extraction failed")
        for row in context["lines"]:
            if record["lines"][row["line"] - 1] != row:
                raise ValueError("Worker returned a different source row")
            visible[row["line"]] = row
    digest = sha256(canonical([visible[n] for n in sorted(visible)])).hexdigest()
    return {"hits": count, "anchors": anchors, "ranges": intervals(visible), "rows_sha256": digest}


def measure(plan):
    for family in ("-4", "-6"):
        if subprocess.check_output(["ip", family, "route", "show", "default"]).strip():
            raise ValueError("Expected an isolated VM")
    for name in ("code_search.py", "context_worker.py", "syntax_context.py", "operation_selection.py"):
        if sha256((LAB / "vm_tools" / name).read_bytes()).hexdigest() != plan["code"][name]:
            raise ValueError("Different VM selector or parser revision")
    config = json.loads((LAB / "config/vm.json").read_bytes())
    directory = Path(config["evidence_dir"]).resolve()
    deployed = load_model()
    trial = plan["candidate"]
    if (deployed["sha256"] != plan["deployed"] or trial["feature_version"] != VERSION
            or trial["features"] != list(FEATURES) or len(trial["weights"]) != len(FEATURES)):
        raise ValueError("Ranking model differs from the experiment")
    output = {}
    with tempfile.TemporaryDirectory() as temp:
        for name, case in plan["cases"].items():
            eid = case["evidence_id"]
            if not re.fullmatch(r"ev_[a-f0-9]{16}", eid):
                raise ValueError("Unexpected evidence ID")
            path = directory / (eid + ".json")
            if path.is_symlink() or path.stat().st_size > 5_000_000:
                raise ValueError("Unexpected evidence file")
            record = json.loads(path.read_bytes())
            if (record["status"] != "ok" or record["tool"] not in {"decompile_dotnet", "decode_python_literals"}
                    or record["evidence_id"] != eid or record["sample_sha256"] != case["sample_sha256"]
                    or sha256(canonical(record["lines"])).hexdigest() != case["output_sha256"]):
                raise ValueError("Evidence differs from original observation")
            entries = []
            for step in case["queries"]:
                options = {k: step[k] for k in ("verify_row_use", "verify_staging", "verify_result_at") if k in step}
                query = step["query"]
                entries.append({
                    "step": step["step"], "query_sha256": sha256(query.encode()).hexdigest(),
                    "deployed": select(record, query, deployed, options, Path(temp)),
                    "candidate": select(record, query, trial, options, Path(temp)),
                })
            output[name] = entries
    return output
