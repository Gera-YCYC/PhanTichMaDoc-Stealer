"""Check the controller's search targets against Ollama responses and VM receipts."""
import argparse
from collections import Counter
import json

from eval.consecutive_runs import measure
from eval.model_identity import audit
from lab_web.cases import ROOT, directory, read
from stealer_agent.journal import dump_json

RUNS = ("20261129T121456_172265da", "20261129T200236_c9bfc5c6")
PUBLIC = ROOT / "deliverables/real-demo-evidence/gomorrah-search-targets.json"


def collect(run):
    identity = audit(run, include_choices=True)
    folder = directory(run)
    checked = measure(folder / "events.jsonl", identity["sample_sha256"])
    report = read(folder / "report.private.json")
    analysis = report["analysis"]
    fields = ("step", "action", "request", "response", "dispatch", "observation",
              "allowed_actions", "ollama_json_matches", "query_matched", "query_options",
              "target", "gap_event", "gap_result")
    return {
        **{k: identity[k] for k in ("run", "sample_sha256", "model_digest", "source_sha256",
           "other_config_sha256", "journal_sha256", "neutral_id", "requests", "responses",
           "dispatches", "observations", "seconds", "tool_errors", "exposure", "status", "verdict")},
        "terminal": checked["journal_tip"], "vm": checked["vm"], "isolated": checked["isolated"],
        "accepted_claims": len(analysis["claims"]), "rejected_claims": len(analysis["rejected_claims"]),
        "missing_verdict_roles": analysis.get("verdict_support_missing"),
        "steps": [{k: row[k] for k in fields if k in row}
                  for row in identity["react_choices"] if row["dispatch"] is not None],
    }


def score(run):
    steps = run["steps"]
    if (not run["isolated"] or not run["terminal"] or len(steps) != run["dispatches"]
            or len({s["step"] for s in steps}) != len(steps)
            or sum(s["observation"] is not None for s in steps) != run["observations"]):
        raise ValueError("Các lần gọi và quan sát khác hồ sơ VM.")
    searches = [s for s in steps if s["action"] == "search_evidence"]
    matched = 0
    for step in searches:
        target = step["target"]
        events = [step["request"], step["response"], target["opened_event"], step["dispatch"],
                  step["observation"], step.get("gap_event")]
        if all(n is not None for n in events) and events != sorted(set(events)):
            raise ValueError("Sai thứ tự yêu cầu, chọn, mở liên kết, gọi VM, quan sát và kiểm.")
        matched += int(all(n is not None for n in events)
                       and step["ollama_json_matches"] is True and step["query_matched"] is True
                       and target["same_source"] is True and target["same_output"] is True
                       and target["scope"] in {"single_source", "per_source"}
                       and target["prompt_edge"] is not None and target["prompt_edge"] == target["opened_edge"])
    return {"calls": len(steps), "searches": len(searches), "matched": matched,
            "scope": dict(Counter(s["target"]["scope"] for s in searches)),
            "outcomes": dict(Counter(s.get("gap_result") or "unrecorded" for s in searches)),
            "single_action_searches": sum(s["allowed_actions"] == 1 for s in searches),
            "single_query_searches": sum(s["query_options"] == 1 for s in searches)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-private", action="store_true")
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    if args.collect or args.verify_private:
        rows = [collect(run) for run in RUNS]
        if args.collect and not PUBLIC.exists():
            dump_json(PUBLIC, rows)
        if rows != read(PUBLIC):
            raise ValueError("Bảng công bố khác hai nhật ký gốc.")
    rows = read(PUBLIC)
    if [r["run"] for r in rows] != list(RUNS) or any(len({r[k] for r in rows}) != 1
            for k in ("sample_sha256", "model_digest")):
        raise ValueError("Khác cặp lượt, mẫu hoặc model đã chọn.")
    for row in rows:
        print(row["run"], json.dumps(score(row)), row["status"], row["verdict"])
