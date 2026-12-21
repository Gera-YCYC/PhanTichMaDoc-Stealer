"""Compare one run's draft and final worksheets, keeping edits separate from agent output."""
import argparse
from hashlib import sha256
import json

from lab_web.cases import directory
from lab_web.grading import load_sheet


def compare_sheets(raw, final):
    before, after = raw["form"], final["form"]
    if before["stage"] != "raw" or after["stage"] != "final" or any(
        not before[key] or before[key] != after[key] for key in ("run_id", "sample_sha256", "journal_tip")
    ):
        raise ValueError("Hai phiếu phải thuộc cùng một lượt, mẫu và nhật ký.")

    draft = {row["claim_key"]: row for row in before["claims"]}
    kept = {row["claim_key"]: row for row in after["claims"]}
    if len(draft) != len(before["claims"]) or len(kept) != len(after["claims"]):
        raise ValueError("Trùng mã nhận định trong phiếu.")
    for key, row in kept.items():
        if key not in draft or any(row[k] != draft[key][k] for k in ("agent_claim", "kind", "citations")):
            raise ValueError("Câu giữ lại khác nội dung hoặc trích dẫn của bản nháp.")

    removed = [key for key in draft if key not in kept]
    result = {
        "run": before["run_id"], "journal_tip": before["journal_tip"],
        "draft": len(draft), "kept": len(kept), "removed": removed,
        "verdicts": [form["verdicts"][0]["predicted"] for form in (before, after)],
        "revisions": [raw["revision"], final["revision"]],
        "conflicts": [], "comparison": None, "pending": None,
    }
    if not all(sheet["score"] and "reference_coverage" in sheet["score"] for sheet in (raw, final)):
        result["pending"] = "Cần chấm đủ hai phiếu trước và sau duyệt với cùng một tệp đáp án."
        return result
    reference, revised = before["reference_set"], after["reference_set"]
    if reference["sha256"] != revised["sha256"]:
        result["pending"] = "Hai phiếu dùng hai bản đáp án khác nhau."
        return result
    # Conflicting judgements on an unchanged sentence confound the effect of filtering.
    result["conflicts"] = [key for key in kept if any(
        draft[key][field] != kept[key][field] for field in ("label", "grounded")
    )]
    if result["conflicts"]:
        result["pending"] = "Cần rà lại nhãn hoặc dẫn chứng của các câu được giữ trên cả hai phiếu."
        return result

    previous, current = reference["mapping"], revised["mapping"]
    lost = [unit for unit in previous if previous[unit] != "missed" and current[unit] == "missed"]
    gained = [unit for unit in previous if previous[unit] == "missed" and current[unit] != "missed"]
    if gained or any(previous[unit] in kept for unit in lost):
        result["pending"] = "Cách gắn câu giữ lại với đáp án thay đổi. Kiểm tra lại các mục trên hai phiếu."
        result["conflicts"] = sorted({previous[u] for u in lost if previous[u] in kept} |
                                     {current[u] for u in gained})
        return result
    result["comparison"] = {
        "reference": reference["sha256"],
        "labels": {key: draft[key]["label"] for key in removed},
        "lost": {unit: previous[unit] for unit in lost},
        "metrics": [sheet["score"]["metrics"] for sheet in (raw, final)],
        "covered": [sheet["score"]["reference_coverage"]["covered"] for sheet in (raw, final)],
        "total": len(previous),
    }
    return result


def review_effect(run):
    final = load_sheet(run, "final")
    data = (directory(run) / "report.private.json").read_bytes()
    if sha256(data).hexdigest() != final["form"]["report_sha256"]:
        raise ValueError("Báo cáo đã thay đổi trong lúc mở phiếu.")
    report = json.loads(data)
    if not report["status"].startswith("completed"):
        raise ValueError("Cần một lượt hoàn tất để đối chiếu hai báo cáo.")
    result = compare_sheets(load_sheet(run, "raw"), final)
    analysis = report["analysis"]
    result["missing_link"] = "data_link_claim_ids" in analysis.get("verdict_support_missing", [])
    result["verdict_limited"] = "stealer_verdict_requires_collection_transfer_and_explicit_data_link" in (
        analysis.get("validation_notes", [])
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    print(json.dumps(review_effect(parser.parse_args().run), ensure_ascii=False, indent=2))
