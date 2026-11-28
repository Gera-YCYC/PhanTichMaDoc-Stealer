"""Rescore two predeclared consumer calls and compare the full development reports."""
import argparse
from hashlib import sha256

from lab_web.cases import ROOT, read
from eval.transfer_report_audit import require

BASE = ROOT / "deliverables/real-demo-evidence"
RUN = "20261128T144150_b8974286"
PLAN = ROOT / "eval/adjudications/processed-write-protocol.json"


def score(verify_live=False):
    plan = read(PLAN)
    parent, current = [read(BASE / f"web-{rid}.json") for rid in (plan["parent_run"], RUN)]
    proof = current["processed_write"]
    require(current["sha256"] == parent["sha256"] == plan["sample_sha256"]
            and current["model_digest"] == parent["model_digest"], "Different model or sample")
    def status(record, key):
        return next(e["status"] for e in record["terminal_edges"] if e["id"] == key)
    require(status(parent, plan["edge"]) == "partial" and status(current, plan["edge"]) == "supported"
            and status(current, "write-archive") == "partial", "Unexpected edge state")
    require(proof["roles"]["operation"] == plan["source_site"]
            and proof["roles"]["invocation"] == plan["source_invocation"]
            and proof["roles"]["producer_call"] == plan["producer_call"], "Different source instance")
    decisions = {c["call"]: c["same_binding"] for c in proof["calls"]}
    pairs = [(decisions.get(p["writer_call"]), p["linked"]) for p in plan["candidate_calls"]]
    require(all(actual is expected for actual, expected in pairs), "Mismatch on a registered call")
    web = proof["web"]
    require([s["width"] for s in web["screens"]] == [390,1360] and not web["errors"] and not web["external"]
            and all(s["calls"] == proof["calls"] and s["ranges"] == proof["ranges"] for s in web["screens"]),
            "Browser did not open the VM locations")
    grades = []
    for case in (parent, current):
        grade = read(BASE / ("transfer-live-" + case["run"] + ".json"))
        require(not grade["unmatched"] and grade["journal_sha256"] == case["journal_sha256"],
                "Missing full report grades")
        grades.append(grade)
    if verify_live:
        from scripts.export_investigation_receipt import export
        from eval.transfer_live_audit import check
        latest = export(RUN)
        require(latest["processed_write"] == proof and latest["journal_sha256"] == current["journal_sha256"],
                "Stored graph differs from the source observations")
        for grade in grades:
            require(check(grade["run"], grade["interaction"]) == grade, "Live grades differ")
    return {"positive":sum(a is True and e for a,e in pairs),
            "negative":sum(a is False and not e for a,e in pairs),
            "beyond_protocol": len(decisions)-len(pairs),
            "report_f1":[g["graded_score"]["f1"] for g in grades],
            "kept_in_report": web["screens"][0]["retained"],
            "protocol_sha256":sha256(PLAN.read_bytes()).hexdigest()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-live", action="store_true", help="Đọc lại nhật ký cục bộ sau khi tắt lab")
    print(score(parser.parse_args().verify_live))
