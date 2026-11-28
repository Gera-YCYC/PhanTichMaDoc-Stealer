"""Check the map's per-step source viewer against the corresponding VM observation."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

from lab_web.cases import ROOT, directory
from stealer_agent.journal import dump_json, verify_journal

CASES = (("20261128T132617_7af6d50a", "message-send"), ("20261128T112458_a0bfcbd3", "send-response"))
BASE = ROOT / "deliverables/real-demo-evidence"
PUBLIC = BASE / "map-search-windows.json"


def read(path: Path):
    return json.loads(path.read_bytes())


def collect():
    rows = []
    for run, edge in CASES:
        browser = read(ROOT / "evidence/local" / f"trace-web-{run}.json")
        path = directory(run) / "events.jsonl"
        verify_journal(path)
        digest = sha256(path.read_bytes()).hexdigest()
        events = [json.loads(line) for line in path.read_bytes().splitlines()]
        log_by_step = {e["step"]: e["model_visible"] for e in events if e["event"] == "observation"}
        results = [e for e in events if e["event"] == "hypothesis_result" and e["edge"] == edge]
        steps = []
        for e in results:
            obs = log_by_step[e["step"]]
            numbers = {line["line"] for line in obs["lines"]}
            anchors = sorted({g["anchor_line"] for g in obs.get("search_groups", [])} & numbers)
            sources = [{"eid": obs["evidence_id"], "output_sha256": obs["output_sha256"], "line": n,
                        "visible_lines": sorted(i for i in numbers if abs(i - n) <= 2)} for n in anchors]
            steps.append({"step": e["step"], "hits": e["hit_count"], "status": e["status"], "sources": sources})
        expected = {"run": run, "edge": edge, "errors": [],
                    "screens": [{"width": w, "steps": steps} for w in (390, 1360)]}
        if expected != browser:
            raise ValueError("Trình duyệt hiển thị khác bước hoặc vị trí VM đã trả.")
        rows.append({"run": run, "edge": edge, "journal_sha256": digest, "widths": [390, 1360], "steps": steps})
    return rows


def check(rows):
    if [(r["run"], r["edge"]) for r in rows] != list(CASES):
        raise ValueError("Bộ hồ sơ khác hai ca đã công bố.")
    counts = []
    for row in rows:
        report = read(BASE / f"web-{row['run']}.json")
        steps = row["steps"]
        ledger = [(g["step"], g["hit_count"], g["status"]) for g in report["gaps"]
                  if g["edge"] == row["edge"] and "status" in g]
        if (row["widths"] != [390, 1360] or row["journal_sha256"] != report["journal_sha256"]
                or [(s["step"], s["hits"], s["status"]) for s in steps] != ledger):
            raise ValueError("Các bước tìm khác biên bản điều tra.")
        sources = [ref for step in steps for ref in step["sources"]]
        if not sources or any(ref["line"] not in ref["visible_lines"] for ref in sources):
            raise ValueError("Thiếu dòng khớp ở vị trí đã mở.")
        counts.append({"run": row["run"], "steps": len(steps), "locations_per_viewport": len(sources)})
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    if args.collect:
        rows = collect()
        check(rows)
        dump_json(PUBLIC, rows)
    print(json.dumps(check(read(PUBLIC))))
