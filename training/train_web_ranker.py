"""Fit a candidate with verified operator labels; compare with the frozen deployed ranker."""

import argparse
from hashlib import sha256
from pathlib import Path
from collections import Counter
from uuid import uuid4
from .build_web_dataset import build
from .train_ranker import metrics, train
from lab_web.cases import ROOT, read
from stealer_agent.journal import dump_json


def within_output(rows, weights, bias):
    # Source line numbers can only be ordered within the same VM output.
    bound = [{**r, "sample":(r["sample_sha256"], r["output_sha256"])} for r in rows]
    return metrics(bound, weights, bias)


def fit_feedback(split_plan=None):
    out = ROOT / "private/web-ranker" / uuid4().hex
    dataset = out / "corpus.json"
    build(ROOT / "evidence/local/web-feedback", dataset, split_plan=split_plan)
    data = read(dataset)
    if not any(r["split"] == "train" and "feedback_sha256" in r for r in data["rows"]):
        raise ValueError(
            "No operator-reviewed training anchor. Validation and test labels cannot update weights."
        )
    w, b, loss = train(data, 300, 0.3, 0.01)
    frozen = read(ROOT / "vm_tools/code_ranker.json")
    compare = {}
    reviewed_scores = {}
    for split in ("train", "validation", "test"):
        rows = [r for r in data["rows"] if r["split"] == split]
        compare[split] = {
            "before": within_output(rows, frozen["weights"], frozen["bias"]),
            "after": within_output(rows, w, b),
        }
        reviewed = [r for r in rows if "feedback_sha256" in r]
        reviewed_scores[split] = {
            "before":within_output(reviewed, frozen["weights"], frozen["bias"]),
            "after":within_output(reviewed, w, b),
        }
    dump_json(
        out / "candidate.json",
        {
            "weights": w,
            "bias": b,
            "features": data["features"],
            "feature_version": data["feature_version"],
        },
    )
    dump_json(out / "loss.json", loss)
    dump_json(
        out / "receipt.json",
        {
            "corpus_sha256": sha256(dataset.read_bytes()).hexdigest(),
            "reviewed": data["web_review_count"],
            "reviewed_per_split":dict(Counter(r["split"] for r in data["rows"] if "feedback_sha256" in r)),
            "reviewed_subset_scores":reviewed_scores,
            "candidate_sha256":sha256((out / "candidate.json").read_bytes()).hexdigest(),
            "loss_sha256":sha256((out / "loss.json").read_bytes()).hexdigest(),
            "baseline_sha256":sha256((ROOT / "vm_tools/code_ranker.json").read_bytes()).hexdigest(),
            "sample_splits":data["sample_splits"],
            "model": "auxiliary logistic retrieval ranker",
            "qwen_weights_updated": False,
            "deployed": False,
            "epochs": 300,
            "lr": 0.3,
            "l2": 0.01,
            "scores": compare,
        },
    )
    return out / "receipt.json"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--splits", type=Path)
    args = p.parse_args()
    print(fit_feedback(read(args.splits) if args.splits else None))
