"""Join operator-reviewed search anchors to the numeric, sample-disjoint ranker corpus."""

import argparse
from hashlib import sha256
import json
import re
from pathlib import Path
from lab_web.cases import ROOT, case, read
from stealer_agent.journal import canonical, dump_json
from vm_tools.code_search import FEATURES, VERSION


def split_assignments(rows, plan=None):
    if plan is not None and not isinstance(plan, dict):
        raise ValueError("Bản phân tập phải là đối tượng JSON.")
    assignments = {}
    for sha, split in [(r["sample_sha256"], r["split"]) for r in rows] + list((plan or {}).items()):
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha) or split not in ("train", "validation", "test"):
            raise ValueError("Phân tập cần SHA-256 của mẫu và giá trị train, validation hoặc test.")
        if assignments.setdefault(sha, split) != split:
            raise ValueError("Một mẫu đã được gán sang hai tập dữ liệu.")
    return assignments


def check_sources(rows):
    owners = {}
    for row in rows:
        if owners.setdefault(row["output_sha256"], row["split"]) != row["split"]:
            raise ValueError("Cùng đầu ra công cụ xuất hiện ở hai tập dữ liệu.")


def feedback_rows(folder):
    for path in sorted(folder.glob("*.json")):
        row = read(path)
        if (sha256(canonical(row)).hexdigest() != path.stem or row.get("schema") != 1
            or row.get("label_origin") != "operator_ui" or row.get("judgment") not in
            ("supports", "name_only", "irrelevant")):
            raise ValueError("Invalid label receipt")
        if "retrieval" in row:
            yield path, row


def build(folder, output, *, split_plan=None):
    data = read(ROOT / "training/corpus/code-reference-v1.json")
    if data["feature_version"] != VERSION or data["features"] != list(FEATURES):
        raise ValueError("Định nghĩa đặc trưng của công cụ khác corpus ban đầu.")
    rows = data["rows"]
    splits = split_assignments(rows, split_plan)
    key = lambda r: (r["sample_sha256"], r["output_sha256"], r["line"], r["query"])
    indexed = {key(r): r for r in rows}
    verified = {}
    run_sources = {}
    for p, r in feedback_rows(folder):
        # Source reports are verified against their terminal journals. Never turn
        # an SLM judgment into a human label, and never move a test sample to train.
        if r["run"] not in run_sources:
            run_sources[r["run"]] = case(r["run"])
        stored = run_sources[r["run"]]
        actual = next((x for x in stored["anchors"] if x["fact"] == r["fact"]), None)
        if (
            not actual
            or stored["sha"] != r["sample_sha256"]
            or stored["sample"] != r["sample"]
            or any(
                actual[k] != r["retrieval"][k]
                for k in ("query", "features", "anchor_sha256")
            )
            or any(actual[k] != r[k] for k in ("output_sha256", "line", "tool"))
            or r.get("end", r["line"]) != actual["end"]
        ):
            raise ValueError("Feedback source no longer matches the verified run")
        if r["sample_sha256"] not in splits:
            raise ValueError(
                "Mẫu mới cần được phân tập qua --splits trước khi train: " + r["sample_sha256"]
            )
        item = {
            k: r[k]
            for k in ("sample", "sample_sha256", "tool", "output_sha256", "line")
        }
        item.update(
            {k: actual[k] for k in ("query", "features", "anchor_sha256")},
            label=int(r["judgment"] == "supports"),
            split=splits[r["sample_sha256"]],
            label_origin="operator_ui_source_linked",
            feedback_sha256=p.stem,
        )
        i = key(item)
        if i in verified and verified[i][1]["label"] != item["label"]:
            raise ValueError(
                "Conflicting feedback for an anchor; reconcile labels before training"
            )
        verified[i] = max(
            [verified.get(i, ("", {})), (r["created"], item)], key=lambda pair: pair[0]
        )
    if not verified:
        raise ValueError("No source-verified operator search labels yet")
    for k, (_, item) in sorted(verified.items()):
        existing = indexed.get(k)
        if existing and (
            existing["features"] != item["features"]
            or existing["anchor_sha256"] != item["anchor_sha256"]
        ):
            raise ValueError("Feature or source revision mismatch")
        item["id"] = (
            existing["id"] if existing else "web_" + item["feedback_sha256"][:16]
        )
        indexed[k] = item
    data.update(
        rows=list(indexed.values()),
        web_review_count=len(verified),
        label_version=2,
        sample_splits=splits,
        parent_dataset_sha256=sha256(
            (ROOT / "training/corpus/code-reference-v1.json").read_bytes()
        ).hexdigest(),
    )
    check_sources(data["rows"])
    dump_json(output, data)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "--output", type=Path, default=ROOT / "private/web-ranker/corpus.json"
    )
    p.add_argument("--splits", type=Path, help="JSON mapping SHA-256 of previously unseen samples to fixed splits")
    args = p.parse_args()
    build(ROOT / "evidence/local/web-feedback", args.output, split_plan=read(args.splits) if args.splits else None)
