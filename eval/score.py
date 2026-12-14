"""Grade independently adjudicated claims using the lecturer's four labels.

This does not ask an LLM to invent ground truth or treat tests as accuracy.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from eval.coursework_gates import evaluate_gates

LABELS = {"correct", "incorrect", "unsupported", "missed"}
LABEL_VI = {
    "correct": "Đúng",
    "incorrect": "Sai",
    "unsupported": "Bịa",
    "missed": "Bỏ sót",
}


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def _fmt_pct(value: float | None) -> str:
    return f"{value * 100:.2f}%" if value is not None else "pending"


def _esc_md(value: object) -> str:
    return str(value or "").replace("|", "\\|").replace("\r\n", " ").replace("\n", " ").strip()


def calculate(data: dict) -> dict:
    if "worksheet_version" in data:
        raise ValueError("Với phiếu theo lượt, dùng python -m eval.run_worksheet score FILE để đối chiếu nhật ký gốc.")
    rows = list(data["claims"])
    for item in data.get("missed_ground_truth_items", []):
        if item.get("label", "missed") != "missed":
            raise ValueError("A ground-truth omission must use the missed label")
        rows.append({**item, "label": "missed"})
    seen = set()
    for row in rows:
        key = (row.get("run_id", data.get("run_id")), row["sample_sha256"], row["claim_key"])
        if key in seen or row["label"] not in LABELS:
            raise ValueError("Duplicate claim or invalid lecturer label")
        seen.add(key)
        if not all(isinstance(row.get(k), str) and row[k].strip() for k in ("reviewer", "truth_reference")):
            raise ValueError("Every adjudication requires a reviewer and ground-truth reference")
        if row["label"] == "correct" and row.get("grounded") is not True:
            raise ValueError("Correct claims must have verified supporting evidence")
    counts = {label: sum(r["label"] == label for r in rows) for label in LABELS}
    predicted = counts["correct"] + counts["incorrect"] + counts["unsupported"]
    precision = ratio(counts["correct"], predicted)
    recall = ratio(counts["correct"], counts["correct"] + counts["missed"])
    f1 = (2 * precision * recall / (precision + recall) if precision + recall else 0) \
        if precision is not None and recall is not None else None
    cases = data.get("verdicts", [])
    for case in cases:
        if (case.get("expected") not in ("benign", "malicious") or not isinstance(case.get("truth_reference"), str)
                or not case["truth_reference"].strip()):
            raise ValueError("Verdict truth must be independently supplied")
    metrics = {"precision": precision, "recall": recall, "f1": f1,
               "hallucination_rate": ratio(counts["unsupported"], predicted),
               "grounding_rate": ratio(sum(r.get("grounded") is True for r in rows if r["label"] != "missed"), predicted),
               "verdict_accuracy": ratio(sum(c["predicted"] == c["expected"] for c in cases), len(cases))}
    if "stability_rate" in data:
        metrics["stability_rate"] = data["stability_rate"]
    gate_evaluation = evaluate_gates(
        metrics,
        runtime=data.get("runtime"),
        yara=data.get("yara"),
        injection=data.get("injection"),
        efficiency=data.get("efficiency"),
    )
    return {"counts": counts, "metrics": metrics, "gate_evaluation": gate_evaluation,
            "dataset_origin": data.get("dataset_origin", "unspecified"),
            "sample_count": len({r["sample_sha256"] for r in rows} | {v["sample_sha256"] for v in cases if v.get("sample_sha256")}),
            "teacher_dataset_complete": data.get("teacher_dataset_complete") is True,
            "acceptance": "requires full dataset coverage and separate runtime/safety evidence"}


def render_grading_markdown(data: dict, scored: dict | None = None) -> str:
    """Xuất bảng đối chiếu từng nhận định theo 4 nhãn chuẩn: Đúng / Sai / Bịa / Bỏ sót."""
    scored = scored or calculate(data)
    counts = scored["counts"]
    metrics = scored["metrics"]
    gates = scored["gate_evaluation"]

    rows = list(data.get("claims", []))
    for item in data.get("missed_ground_truth_items", []):
        rows.append({**item, "label": "missed"})

    lines: list[str] = [
        "# Bảng Đánh Giá Chi Tiết Nhận Định (4 Nhãn Chuẩn)",
        "",
        "## 1. Tổng Hợp Chỉ Số & Ngưỡng Nghiệm Thu",
        "",
        "| Chỉ số | Giá trị đo | Ngưỡng Đạt mục tiêu | Ngưỡng Xuất sắc | Trạng thái |",
        "|---|---:|---:|---:|---|",
        f"| Precision `Đúng / (Đúng + Sai + Bịa)` | {_fmt_pct(metrics['precision'])} | ≥ 80,00% | ≥ 80,00% | `{gates['accuracy']['precision']['status']}` |",
        f"| Recall `Đúng / (Đúng + Bỏ sót)` | {_fmt_pct(metrics['recall'])} | ≥ 70,00% | ≥ 70,00% | `{gates['accuracy']['recall']['status']}` |",
        f"| F1-Score | {_fmt_pct(metrics['f1'])} | ≥ 75,00% | ≥ 80,00% | target=`{gates['accuracy']['f1_target']['status']}` · excellent=`{gates['accuracy']['f1_excellent']['status']}` |",
        f"| Verdict đúng mẫu lab | {_fmt_pct(metrics['verdict_accuracy'])} | 100,00% | 100,00% | `{gates['accuracy']['verdict_accuracy']['status']}` |",
        f"| Hallucination `Bịa / tổng nhận định` | {_fmt_pct(metrics['hallucination_rate'])} | ≤ 5,00% | ≤ 5,00% | `{gates['trust']['hallucination_rate']['status']}` |",
        f"| Grounding | {_fmt_pct(metrics['grounding_rate'])} | ≥ 90,00% | ≥ 90,00% | `{gates['trust']['grounding_rate']['status']}` |",
        "",
        f"**Số lượng theo nhãn:** Đúng = `{counts['correct']}` · Sai = `{counts['incorrect']}` · Bịa = `{counts['unsupported']}` · Bỏ sót = `{counts['missed']}`",
        "",
        "## 2. Bảng Đối Chiếu Từng Nhận Định",
        "",
        "| ID | Agent nói | Thực tế (đáp án) | Phân loại (Đúng / Sai / Bịa / Bỏ sót) | Dẫn chứng |",
        "|---|---|---|---|---|",
    ]

    for idx, row in enumerate(rows, 1):
        claim_id = _esc_md(row.get("claim_key") or f"M{idx}")
        label = row["label"]
        label_vi = LABEL_VI[label]
        agent_said = _esc_md(
            row.get("agent_claim") or row.get("text") or ("(Không nêu)" if label == "missed" else "")
        )
        truth_text = _esc_md(
            row.get("actual") or row.get("expected_text") or row.get("proposition") or row.get("truth_reference")
        )
        ref_cite = _esc_md(row.get("truth_reference") or "")
        lines.append(f"| {claim_id} | {agent_said} | {truth_text} | **{label_vi}** | {ref_cite} |")

    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("adjudications")
    parser.add_argument("--output", default="evaluation.json")
    parser.add_argument("--markdown", type=Path, default=None, help="Xuất thêm bảng đối chiếu Markdown 4 nhãn chuẩn.")
    args = parser.parse_args()
    data = json.loads(Path(args.adjudications).read_text(encoding="utf-8"))
    result = calculate(data)
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.markdown is not None:
        args.markdown.write_text(render_grading_markdown(data, result), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
