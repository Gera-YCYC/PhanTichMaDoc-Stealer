"""Pool explicit final-stage human worksheets. A missing review keeps cohort scores open."""
import argparse
import json
from pathlib import Path

from eval.score import calculate
from eval.run_worksheet import grade
from lab_web.cases import directory, read
from lab_web.grading import load_sheet, verified_source
from scripts.report_experiment_receipt import summarize
from stealer_agent.journal import dump_json


TARGETS = {"precision":.8, "recall":.7, "f1":.75, "hallucination_rate":.05, "grounding_rate":.9, "verdict_accuracy":1.0}


def pool(dossiers):
    if not dossiers:
        raise ValueError("Chọn các lượt cần chấm.")
    seen = set()
    claims, missed, verdicts, progress, inventories = [], [], [], [], []
    configs = set()
    for receipt, sheet in dossiers:
        form = sheet["form"]
        sample = receipt["sample_sha256"]
        if (sample in seen or (form["run_id"],form["sample_sha256"],form["stage"]) != (receipt["run_id"],sample,"final")):
            raise ValueError("Mỗi mẫu trong bảng cần đúng một phiếu cuối của lượt đã chọn.")
        seen.add(sample)
        configs.add((receipt["model"]["digest"], receipt["source_manifest_sha256"],receipt["config_sha256_excluding_sample"]))
        ready = sheet["score"] is not None
        progress.append({"run":form["run_id"],"sample_sha256":sample,"journal_tip":form["journal_tip"],
                         "revision":sheet["revision"],"claims":len(form["claims"]),"ready":ready})
        if ready:
            if "reference_coverage" in sheet["score"]:
                inventories.append(sheet["score"]["reference_coverage"])
            claims.extend(form["claims"])
            missed.extend(form["missed_ground_truth_items"])
            verdicts.extend(form["verdicts"])
    same = len(configs) == 1 and all(next(iter(configs)))
    result = {"cases":progress, "same_model_source_config":same, "reviewed":sum(r["ready"] for r in progress),
              "targets":TARGETS, "score":None, "meets_target_on_selected_samples":None}
    if same and result["reviewed"] == len(progress):
        grade = calculate({"claims":claims,"missed_ground_truth_items":missed,"verdicts":verdicts,
                           "dataset_origin":"local_coursework_review"})
        result["score"] = grade
        if len(inventories) == len(progress):
            total = sum(c["total"] for c in inventories)
            covered = sum(c["covered"] for c in inventories)
            result["reference_coverage"] = {"total":total, "covered":covered, "missed":total-covered,
                                            "ratio":covered/total if total else None,
                                            "sha256":[c["sha256"] for c in inventories]}
        comparisons = {}
        for name, threshold in TARGETS.items():
            value = grade["metrics"][name]
            comparisons[name] = None if value is None else (
                value <= threshold if name == "hallucination_rate" else value >= threshold)
        result["meets_target_on_selected_samples"] = comparisons
    return result


def report(runs):
    if len(runs) != len(set(runs)):
        raise ValueError("Có mã lượt lặp.")
    return pool([(summarize(directory(run)), load_sheet(run,"final")) for run in runs])


def from_files(files):
    dossiers = []
    for path in files:
        form = read(Path(path))
        run = form["run_id"]
        score = grade(form, verified_source(run, "final"))
        dossiers.append((summarize(directory(run)), {"form":form, "score":score, "revision":None}))
    return pool(dossiers)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+")
    parser.add_argument("--files", action="store_true", help="Verify completed JSON worksheets against local journals")
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    try:
        result = from_files(args.inputs) if args.files else report(args.inputs)
    except (ValueError, KeyError, OSError, TypeError) as error:
        parser.exit(1, f"Bảng phiếu chưa chấm được. {error}\n")
    if args.output:
        dump_json(args.output, result)
    print(json.dumps(result,indent=2))
