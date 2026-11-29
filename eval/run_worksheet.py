"""Prepare and verify a private grading sheet for one journaled run."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from eval.score import calculate
from eval.reference_sheet import coverage, reference_units
from lab_web.cases import ROOT, directory, read
from stealer_agent.journal import verify_journal
from stealer_agent.redaction import redact_document


def worksheet(run, stage):
    if stage not in ("raw", "final"):
        raise ValueError("Chọn báo cáo raw hoặc final.")
    folder = directory(run)
    journal = folder / "events.jsonl"
    verify_journal(journal)
    terminal = json.loads(journal.read_bytes().splitlines()[-1])
    if terminal["event"] != "run_finished":
        raise ValueError("Lượt chưa hoàn tất.")
    result = terminal["result"]
    if result["run_id"] != run or result != read(folder / "report.private.json"):
        raise ValueError("Báo cáo khác bản ghi cuối.")
    final = result["analysis"]
    if stage == "raw":
        report = read(folder / "report.model-raw.json")
        if report["verdict"] != final.get("proposed_verdict", final["verdict"]):
            raise ValueError("Verdict thô khác verdict được lưu trước khi duyệt.")
        original = {c["id"]:c for c in report["claims"]}
        combined = [*final["claims"], *(r["claim"] for r in final.get("rejected_claims", []))]
        if (len(original) != len(report["claims"]) or len(original) != len(combined)
                or original != {c["id"]:c for c in combined}):
            raise ValueError("Các nhận định thô khác nội dung được lưu trong nhật ký.")
    else:
        report = final
    sha = result["sample_sha256"]
    display, _ = redact_document(report)
    if len({c["id"] for c in display["claims"]}) != len(display["claims"]):
        raise ValueError("Trùng mã nhận định.")
    claims = []
    for claim in display["claims"]:
        refs = [{"evidence_id":r["evidence_id"], "line":r["line"], "end":r.get("end_line", r["line"])}
                for r in claim["evidence"]]
        claims.append({"run_id":run, "sample_sha256":sha, "claim_key":claim["id"], "kind":claim["kind"],
                       "agent_claim":claim["text"], "citations":refs, "label":None, "grounded":None,
                       "reviewer":"", "truth_reference":""})
    return {"worksheet_version":1, "stage":stage, "run_id":run, "sample_sha256":sha,
            "dataset_origin":"local_coursework_review", "journal_tip":terminal["sha256"],
            "report_sha256":sha256((folder / ("report.model-raw.json" if stage=="raw" else "report.private.json")).read_bytes()).hexdigest(),
            "claims":claims, "missed_ground_truth_items":[],
            "reference_review":{"complete":False, "reviewer":"", "truth_reference":""},
            "verdicts":[{"sample_sha256":sha, "predicted":report["verdict"], "expected":None, "truth_reference":""}]}


def grade(form, source):
    editable = {"claims", "missed_ground_truth_items", "reference_review", "verdicts"}
    if any(form.get(k) != v for k,v in source.items() if k not in editable):
        raise ValueError("Thông tin lượt chạy hoặc hash nguồn đã thay đổi.")
    rows = form["claims"]
    if len(rows) != len(source["claims"]):
        raise ValueError("Số nhận định khác nhật ký của lượt chạy.")
    if "reference_set" in form and not reference_units(form["reference_set"], form):
        raise ValueError("Đáp án chỉ chốt nhãn toàn tệp. Chưa có bộ mục để chấm chất lượng nhận định.")
    for row, original in zip(rows, source["claims"], strict=True):
        if any(row.get(k) != v for k,v in original.items() if k not in {"label","grounded","reviewer","truth_reference"}):
            raise ValueError("Nội dung nhận định hoặc trích dẫn đã thay đổi.")
        if row.get("label") not in ("correct","incorrect","unsupported") or type(row.get("grounded")) is not bool:
            raise ValueError("Cần chấm từng nhận định và kiểm dẫn chứng.")
        if row["label"] == "unsupported" and row["grounded"]:
            raise ValueError("Nhãn bịa mâu thuẫn với lựa chọn dẫn chứng hỗ trợ câu.")
    for row in [*rows, *form["missed_ground_truth_items"]]:
        if "actual" in row and (not isinstance(row["actual"], str) or not row["actual"].strip()):
            raise ValueError("Cần ghi điều thực tế đối chiếu.")
    reference = form["reference_review"]
    bound = coverage(form) if "reference_set" in form else None
    if reference.get("complete") is not True or not all(isinstance(reference.get(k),str) and reference[k].strip()
                                                        for k in ("reviewer","truth_reference")):
        raise ValueError("Cần đối chiếu đủ mục bỏ sót với đáp án có nguồn.")
    for row in form["missed_ground_truth_items"]:
        if row.get("sample_sha256") != source["sample_sha256"] or row.get("run_id",source["run_id"]) != source["run_id"]:
            raise ValueError("Mục bỏ sót thuộc mẫu hoặc lượt khác.")
    verdict, = form["verdicts"]
    if any(verdict.get(k) != source["verdicts"][0][k] for k in ("sample_sha256","predicted")):
        raise ValueError("Verdict dự đoán đã bị sửa.")
    result = calculate({"run_id":source["run_id"], "claims":rows, "dataset_origin":source["dataset_origin"],
                        "missed_ground_truth_items":form["missed_ground_truth_items"], "verdicts":[verdict]})
    marked = [*rows, *({**r, "label":"missed"} for r in form["missed_ground_truth_items"])]
    kinds = ("behavior", "ioc", "attack")
    if any(r.get("kind") == "observation" for r in marked):
        kinds += ("observation",)
    if all(r.get("kind") in kinds for r in marked):
        result["by_kind"] = {}
        for kind in kinds:
            scored = calculate({"claims":[r for r in marked if r["kind"] == kind]})
            result["by_kind"][kind] = {"counts":scored["counts"], "metrics":scored["metrics"]}
    return {**result, "run_id":source["run_id"], "stage":source["stage"], "journal_tip":source["journal_tip"],
            **({"reference_coverage":bound} if bound is not None else {})}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    export = modes.add_parser("export")
    export.add_argument("run")
    export.add_argument("--stage", choices=("raw","final"), default="final")
    score = modes.add_parser("score")
    score.add_argument("file", type=Path)
    score.add_argument("--reference-sha256", help="Đối chiếu với mã băm do người lập đáp án cung cấp riêng.")
    args = parser.parse_args()
    if args.action == "score":
        form = read(args.file)
        try:
            if args.reference_sha256 and form.get("reference_set", {}).get("sha256") != args.reference_sha256.lower():
                raise ValueError("Phiếu thiếu đáp án hoặc mã băm khác biên bản đã chốt.")
            result = grade(form, worksheet(form["run_id"],form["stage"]))
        except (ValueError, KeyError, TypeError) as error:
            parser.exit(1, f"Phiếu chưa chấm được. {error}\n")
        print(json.dumps(result, indent=2))
        return
    form = worksheet(args.run, args.stage)
    path = ROOT / "private/manual-review" / (args.run + "-" + args.stage + ".json")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf8") as handle:
            json.dump(form, handle, ensure_ascii=False, indent=2)
    except FileExistsError:
        parser.exit(1, f"Đã có phiếu tại {path}.\n")
    print(path)


if __name__ == "__main__":
    main()
