"""Compare three baseline and three combined-ranker investigations of one file."""
import argparse
from collections import Counter
import json
from math import isfinite
import re
from statistics import mean

from eval.consecutive_runs import compare, digest, measure, selected
from eval.verdict_reference import expected_verdict
from eval.vm_input_runs import require
from lab_web.cases import ROOT, samples
from lab_web.grading import load_sheet
from stealer_agent.journal import verified_entries
from stealer_agent.ranker_policy import BASELINE_SHA, CANDIDATE_SHA, SOURCE_TOOLS, WEIGHTS, verify_selection


ORDER = ("baseline",) * 3 + ("consensus",) * 3
COSTS = ("elapsed_s", "tool_calls", "tool_errors", "model_calls", "prompt_tokens", "completion_tokens",
         "host_peak_rss_bytes", "model_vram_bytes_after_run", "api_cost_usd")
SCORES = ("precision", "recall", "f1", "grounding_rate", "hallucination_rate", "verdict_accuracy")
TOKEN_FIELDS = ("prompt_tokens", "completion_tokens")


def search_choice(request, raw, combined):
    """Verify the selection against the dispatched query and the actual returned evidence."""
    if raw["status"] != "ok" or raw["tool"] not in SOURCE_TOOLS:
        return None
    args = request["arguments"]
    require(args.get("consensus_ranker", False) is combined and not args.get("previous_anchors")
            and not args.get("occurrence_order") and args["query"] == raw["search_query"]
            and args["evidence_id"] == raw["evidence_id"], "Kết quả tìm khác lệnh đã gửi.")
    if combined:
        return verify_selection(raw)["selected"]
    require("ranker_comparison" not in raw, "Lượt gốc trả kết quả kết hợp.")
    if raw.get("retrieval_model_sha256") != BASELINE_SHA:
        return "unknown"
    return "deployed"


def count_inference(counts, event):
    counts["model_calls"] += 1
    for key in TOKEN_FIELDS:
        value = event["metrics"].get(key)
        if value is None:
            counts[key] = None
        else:
            require(type(value) is int and value >= 0, "Số token trong nhật ký không hợp lệ.")
            if counts[key] is not None:
                counts[key] += value


def trace(path, row):
    """Compute comparable settings and costs from the exact snapshot measured for stability."""
    with path.open("rb") as stream:
        events = verified_entries(stream)
        first = next(events)
        config = dict(first["config"])
        combined = config.pop("consensus_ranker", False)
        require(type(combined) is bool, "Cờ chế độ kết hợp không hợp lệ.")
        mode = "consensus" if combined else "baseline"
        if config.get("fresh_context") or config.get("occurrence_order"):
            mode = "other"
        files, pending, selections, counts = {}, {}, Counter(), Counter()
        inference = []
        responses = []
        semantic_reply = None
        terminal = None
        for event in events:
            kind = event["event"]
            counts[kind] += 1
            if kind == "source_version":
                files = dict(event["files"])
            elif kind == "action_dispatched":
                step = event["step"]
                require(step not in pending, "Trùng bước gọi công cụ.")
                pending[step] = event
            elif kind == "observation":
                request = pending.pop(event["step"], None)
                require(request and request["action"] == event.get("action", request["action"]),
                        "Quan sát thiếu lệnh công cụ tương ứng.")
                if request["action"] == "search_evidence" and mode != "other":
                    choice = search_choice(request, event["raw"], combined)
                    if choice:
                        selections[choice] += 1
            elif kind == "model_request":
                inference.append((event["step"], event.get("phase")))
            elif kind == "model_response":
                responses.append((event["step"], event.get("phase")))
                count_inference(counts, event)
                if event.get("phase") == "legacy_semantic_review":
                    semantic_reply = (event["sequence"], event["response"], event["metrics"])
            elif kind == "local_semantic_check":
                # Current reviewers log the same reply twice. Early journals only wrote the check.
                if semantic_reply is not None:
                    require(semantic_reply == (event["sequence"] - 1, event["response"], event["metrics"]),
                            "Kết quả duyệt khác phản hồi mô hình.")
                    semantic_reply = None
                else:
                    require(responses and all(phase is None for _, phase in responses),
                            "Lần duyệt thiếu phản hồi mô hình tương ứng.")
                    counts["standalone_checks"] += 1
                    count_inference(counts, event)
            elif kind == "run_finished":
                terminal = event

    require((terminal and terminal["sha256"]) == row["journal_tip"]
            and digest(first["config"]) == row["config"] and (not files or digest(files) == row["source"]),
            "Nhật ký thay đổi trong lúc kiểm tra. Hãy đọc lại.")
    checkpoint = files.pop(WEIGHTS, None)
    errors = []
    if any(not phase for _, phase in inference + responses):
        errors.append("Nhật ký thiếu tên giai đoạn gọi mô hình.")
    if selections["unknown"]:
        errors.append("Có kết quả tìm không khớp bộ xếp hạng gốc.")
    if files.get("vm_tools/code_ranker.json") != BASELINE_SHA or checkpoint != (CANDIDATE_SHA if combined else None):
        errors.append("Thiếu hoặc sai trọng số xếp hạng.")
    if not config.get("neutral_sample_id"):
        errors.append("Thiếu xác nhận ẩn tên mẫu.")
    metrics = {}
    if row["status"].startswith("completed"):
        recorded = terminal["result"]["metrics"]
        if pending or not inference or inference != responses:
            errors.append("Yêu cầu và phản hồi chưa khớp theo từng bước.")
        for key, event in (("model_calls", "model_calls"), ("tool_calls", "action_dispatched"),
                           ("prompt_tokens", "prompt_tokens"), ("completion_tokens", "completion_tokens")):
            value = recorded.get(key)
            if key in TOKEN_FIELDS and (value is None or counts[event] is None):
                continue
            require(type(value) is int and value == counts[event], "Tổng số lần gọi hoặc token khác nhật ký.")
        for key in COSTS:
            value = recorded.get(key)
            require(value is None or type(value) in (int, float) and isfinite(value) and value >= 0,
                    "Số liệu chi phí không hợp lệ.")
            metrics[key] = None if key in TOKEN_FIELDS and counts[key] is None else value
        if any(metrics[key] is None for key in COSTS[:6]):
            errors.append("Thiếu số liệu thời gian, công cụ hoặc token.")
        if not selections and mode != "other":
            errors.append("Chưa có lần tìm mã nguồn thành công để so sánh.")
    return {"mode": mode, "settings": digest(config), "code": digest(files) if files else None,
            "manifest": files, "issues": errors,
            "searches": sum(selections.values()), "switched": selections["candidate"], "cost": metrics,
            "requests": counts["model_request"], "responses": counts["model_response"],
            "standalone_checks": counts["standalone_checks"]}


def graded(row, expected):
    sheet = load_sheet(row["run"], "final")
    form, score = sheet["form"], sheet["score"]
    require(form["journal_tip"] == row["journal_tip"], "Phiếu chấm khác nhật ký.")
    if not score or "reference_coverage" not in score:
        return None
    reference = form["reference_set"]
    verdict = reference["document"]["expected_verdict"]
    require(expected is None or expected == verdict, "Nhãn trên phiếu khác danh mục theo SHA-256.")
    return {"reference": reference["sha256"], "revision": sheet["revision"], "metrics": score["metrics"],
            "missed": score["counts"]["missed"], "coverage": score["reference_coverage"]["ratio"],
            "matched": sorted(key for key, claim in reference["mapping"].items() if claim != "missed")}


def average(rows, keys):
    return {key: mean(row[key] for row in rows) if all(row[key] is not None for row in rows) else None
            for key in keys}


def code_changes(before, after):
    """Only expose known runtime module names. Never include host paths or sample names."""
    if not before or not after:
        return None
    changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
    shown = [key for key in changed if re.fullmatch(
        r"(?:stealer_agent|vm_tools)/[a-zA-Z_][a-zA-Z_0-9]{0,95}\.py|vm_tools/code_ranker\.json", key)]
    return {"count": len(changed), "modules": shown}


def compare_trials(rows, expected):
    reasons = []
    require(1 <= len(rows) <= 6 and len({row["run"] for row in rows}) == len(rows), "Lặp mã lượt.")
    if len(rows) < 6:
        reasons.append(f"Đã ghi {len(rows)}/6 lần thử trên cùng tệp.")
    if any(row["mode"] != ORDER[i] for i, row in enumerate(rows)):
        reasons.append("Thứ tự cần có là ba lượt gốc, sau đó ba lượt kết hợp.")
    if any(not row["status"].startswith("completed") for row in rows):
        reasons.append("Có lượt chưa hoàn tất. Kiểm tra nhật ký trước khi chốt đợt đo.")
    if not all(row["isolated"] for row in rows):
        reasons.append("Thiếu xác nhận VM cô lập.")
    if any(span["quote_match"] == "unverified" for row in rows for claim in row["claims"] for span in claim["spans"]):
        reasons.append("Có trích dẫn khác cả quan sát gốc lẫn bản đã lọc.")
    for key, label in [("code", "mã nguồn"), ("settings", "cấu hình hoặc ngân sách"),
                       ("vm", "VM hoặc công cụ"), ("model", "trọng số SLM")]:
        values = {row[key] for row in rows}
        if None in values or len(values) > 1:
            changed = [str(i) for i, row in enumerate(rows, 1) if not row[key] or row[key] != rows[0][key]]
            reasons.append("Khác hoặc thiếu " + label + " ở lượt " + ", ".join(changed) + ".")
    reasons.extend(dict.fromkeys(issue for row in rows for issue in row["issues"]))
    out = {"reasons": reasons, "measurements": None, "scores": None, "grading": None}
    if reasons:
        return out
    arms = {"baseline": rows[:3], "consensus": rows[3:]}
    measurements = {}
    for mode, group in arms.items():
        comparison = compare(group)
        if comparison["reasons"]:
            reasons.extend(comparison["reasons"])
            return out
        measurements[mode] = {"cost": average([row["cost"] for row in group], COSTS),
                              "stability": comparison["score"]["claims"],
                              "verdict_correct": sum(r["verdict"] == expected for r in group) if expected else None}
    out["measurements"] = measurements
    grades = [r["grade"] for r in rows if r["grade"] is not None]
    if len(grades) < 6:
        out["grading"] = f"Đã có {len(grades)}/6 phiếu cuối đủ điểm và gắn đáp án."
    elif len({g["reference"] for g in grades}) != 1:
        out["grading"] = "Mã băm đáp án khác nhau giữa các lượt."
    else:
        scores = {}
        for mode, group in arms.items():
            marks = [row["grade"] for row in group]
            scores[mode] = {**average([g["metrics"] for g in marks], SCORES),
                            **average(marks, ("missed", "coverage"))}
        frequency = [Counter(unit for g in block for unit in g["matched"]) for block in (grades[:3], grades[3:])]
        before, after = frequency
        out["scores"] = scores
        out["changes"] = [{"unit": key, "before": before[key], "after": after[key]}
                          for key in sorted(before.keys() | after.keys()) if before[key] != after[key]]
    return out


def study(anchor):
    sample, paths = selected(ROOT / "runs", anchor, samples(), limit=6)
    expected = expected_verdict(ROOT, sample)
    rows = []
    for path in paths:
        row = measure(path, sample)
        row.update(trace(path, row))
        row["grade"] = graded(row, expected) if row["status"].startswith("completed") else None
        rows.append(row)
    result = compare_trials(rows, expected)
    public = []
    for row in rows:
        summary = {key: value for key, value in row.items() if key not in ("sample", "claims", "manifest")}
        summary["changes_from_first"] = code_changes(rows[0]["manifest"], row["manifest"])
        public.append(summary)
    return {"sample_sha256": sample, "expected": expected, "attempts": public, **result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("anchor", help="First baseline run ID on this sample")
    print(json.dumps(study(parser.parse_args().anchor), ensure_ascii=False, indent=2))
