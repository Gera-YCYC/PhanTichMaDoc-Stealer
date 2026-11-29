"""Verify two unlabelled VM admissions and score the first whole-file analysis per digest."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from eval.model_identity import audit
from scripts.report_experiment_receipt import additional_measurements
from stealer_agent.journal import canonical, dump_json, verified_entries
from stealer_agent.vm_inputs import KIND, identity_fields

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "deliverables/real-demo-evidence/vm-input-runs.json"
ROSTER = ("20261129T110555_99fbbfa3", "20261129T110710_03ee2386", "20261129T111455_79244c59")
NAMES = ("clean_ytdlp_20240806.bin", "clean_ms_aspnet_regbrowsers.bin", "clean_ytdlp_20240806.bin")


def read(path):
    return json.loads(path.read_bytes().decode("utf-8-sig"))


def require(value, message):
    if not value:
        raise ValueError(message)


def collect():
    results = []
    for run in ROSTER:
        identity = audit(run, include_choices=True)
        folder = ROOT / "runs" / run
        journal = (folder / "events.jsonl").read_bytes()
        events = list(verified_entries(journal.splitlines()))
        result = read(folder / "report.private.json")
        require(result == events[-1].get("result") and result["evidence_kind"] == KIND, "Terminal report differs")
        require(identity["journal_sha256"] == sha256(journal).hexdigest(), "Journal changed during audit")
        pages = read(folder / "verified-identify-pages.json")
        first = next(e["raw"] for e in events if e["event"] == "observation" and e["raw"]["tool"] == "identify")
        require(pages[0] == first and len(pages) == first["page_count"], "Different identify evidence")
        for i, page in enumerate(pages):
            require(page["page"] == i and all(page[k] == first[k] for k in (
                "evidence_id", "sample", "tool", "sample_sha256", "status", "output_sha256", "total_lines", "page_count")),
                "Identify pages differ")
        steps = [choice for choice in identity["react_choices"] if choice.get("dispatch") is not None]
        scans = additional_measurements(folder, result, identity["journal_sha256"]).get("subsequent_vm_yara_scans", [])
        results.append({"identity": {k:identity[k] for k in ("run","sample","sample_sha256","model_digest","source_sha256",
                       "journal_sha256","neutral_id","model_id","exposure","dispatches","responses","seconds","status","verdict")},
                        "steps":steps, "successful_tools":result["successful_tools"], "claims":len(result["analysis"]["claims"]),
                        "file_facts":result["file_facts"], "page_lines":[p["lines"] for p in pages],
                        "output_sha256":first["output_sha256"], "scans":[{k:s[k] for k in ("matched","scan_journal_sha256")} for s in scans],
                        "stopped_for_memory":any(e["event"]=="run_error" and e["error"].startswith("ResourceBudgetExceeded:") for e in events),
                        "memory_floor_mib":events[0]["config"].get("minimum_free_ram_mb", 256),
                        "minimum_available_bytes":result["metrics"]["minimum_observed_host_available_memory_bytes"]})
    return {"runs":results, "windows":read(ROOT/"private/vm-input-windows-signer.json"),
            "yt_dlp":read(ROOT/"private/vm-input-yt-checksums.json")}


def score(receipt):
    corpus = read(ROOT / "eval/corpora/real-yara-development-v3.json")["source_manifest"]["rows"]
    refs = {s["sample"]:s for s in corpus}
    sig = receipt["windows"]
    require(sig["status"] == "Valid" and sig["type"] == "Catalog" and sig["publisher"] == refs[NAMES[1]]["publisher"]
            and sig["sha256"] == refs[NAMES[1]]["sha256"], "Windows reference differs")
    sums = receipt["yt_dlp"]
    require(sums["line"].split() == [refs[NAMES[0]]["sha256"], "yt-dlp.exe"] and sums["source"] == refs[NAMES[0]]["checksum_source"],
            "Release reference differs")
    seen, out = set(), []
    for row, run, name in zip(receipt["runs"], ROSTER, NAMES, strict=True):
        a, ref = row["identity"], refs[name]
        require(ref["positive"] is False and a["run"] == run and a["sample"] == name and
                a["sample_sha256"] == ref["sha256"] and a["model_id"] == "case.bin" and a["neutral_id"] and
                not any(a["exposure"].values()), "Model exposure or input identity differs")
        pages = row["page_lines"]
        lines = [r for p in pages for r in p]
        require(sha256(canonical(lines)).hexdigest()==row["output_sha256"] and
                [r["line"] for r in lines]==list(range(1,len(lines)+1)), "Incomplete identify rows")
        fields = identity_fields(json.loads("".join(r["text"] for r in lines)))
        require(identity_fields(row["file_facts"])==fields and fields["sha256"]==ref["sha256"] and fields["size_bytes"]==ref["bytes"],
                "Routing facts differ from VM source")
        counter = Counter(s["action"] for s in row["steps"])
        for s in row["steps"]:
            require(s["ollama_json_matches"] is True and s["request"] < s["response"] < s["dispatch"] < s["observation"]
                    and s["action"] in s["allowed_names"] and len(set(s["allowed_names"])) == s["allowed_actions"],
                    "A tool call lacks a matching model choice or observation")
        require(len(row["scans"]) == 1 and all(type(s["matched"]) is bool and len(s["scan_journal_sha256"]) == 64
                    for s in row["scans"]), "Missing subsequent VM scan")
        if row["stopped_for_memory"]:
            require(0 <= row["minimum_available_bytes"] < row["memory_floor_mib"] * 1024**2
                    and a["status"] == "incomplete", "Resource stop conflicts with measurements")
        required = {"unpack_pyinstaller","decompile_python"} if fields.get("pyinstaller_cookie_present") else {"decompile_dotnet"}
        require(row["steps"][0]["action"]=="identify" and a["dispatches"]==sum(counter.values()) and
                (fields.get("pyinstaller_cookie_present") or fields["is_dotnet"]) and
                required.issubset(counter) and required.issubset(row["successful_tools"]), "Missing branch tools")
        out.append({"run":run, "sample":name, "digest":a["sample_sha256"], "journal_sha256":a["journal_sha256"],
                    "first":a["sample_sha256"] not in seen, "verdict":a["verdict"], "correct":a["verdict"]=="benign",
                    "status":a["status"], "calls":a["dispatches"], "actions":dict(counter), "claims":row["claims"],
                    "model_calls":a["responses"], "seconds":a["seconds"], "minimum_available_bytes":row["minimum_available_bytes"],
                    "memory_stop":row["stopped_for_memory"], "memory_floor_mib":row["memory_floor_mib"], "identify_pages":len(pages),
                    "choices":row["steps"], "yara":[s["matched"] for s in row["scans"]]})
        seen.add(a["sample_sha256"])
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    if args.collect or args.verify_private:
        measured = collect()
        score(measured)
        if args.collect and not PUBLIC.exists():
            dump_json(PUBLIC, measured)
        require(read(PUBLIC)==measured, "Portable receipt differs from private journals")
    print(json.dumps(score(read(PUBLIC)),indent=2))
