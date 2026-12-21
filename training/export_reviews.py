"""Build a new private dataset from approved decisions and verify it again before training."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import tempfile
from uuid import uuid4

from lab_web.cases import ROOT, history, trusted_report
from stealer_agent.journal import dump_json
from training import review_queue
from training.review_cards import candidates, digest, require
from training.validate_dataset import load_and_validate, validate_records


PLAN = ROOT / "private/manual-review/qwen-splits.json"
DATA = ROOT / "private/qwen-review-data"
SPLITS = ("train", "validation", "test")


def list_sources():
    """List the actual sample hashes locally, without presuming a family or split."""
    sources = {}
    for row in history():
        if row["model"] != "qwen3:8b" or not row["status"].startswith("completed"):
            continue
        report = trusted_report(row["run"])
        source = sources.setdefault(report["sample_sha256"], {"sample": row["sample"], "runs": []})
        source["runs"].append(row["run"])
    return sources


def approved(db, card, vote, family):
    """Both the author's draft and the signature must apply to exactly this prompt and answer."""
    previous = db.execute("SELECT payload FROM revisions WHERE run=? AND id=? AND revision=?",
                          (card["run"], card["id"], vote["revision"] - 1)).fetchone()
    require(previous and not card["excluded"], "Thiếu bản nháp hoặc có dữ liệu nhạy cảm.")
    proposal = json.loads(previous[0])
    require(proposal["state"] == "pending" and proposal["id"] == vote["id"] == card["id"]
            and vote["answer"] == proposal["answer"] and vote["answer_sha256"] == digest(vote["answer"])
            and proposal["answer_sha256"] == vote["answer_sha256"]
            and len(vote["reviewers"]) == 2 and proposal["reviewers"] == vote["reviewers"][:1]
            and len({review_queue.reviewer_id(x) for x in vote["reviewers"]}) == 2,
            "Hai người cần xác nhận cùng câu trả lời.")
    keep = ("id", "task", "sample_sha256", "run", "claim_id", "source_evidence", "journal_tip",
            "prompt_sha256", "prompt_messages")
    return {**{key: card[key] for key in keep}, "family_id": family,
            "completion": vote["answer"],
            "review": {"approved": True, "synthetic": False, "redacted": True,
                       "reviewers": vote["reviewers"], "revision": vote["revision"],
                       "answer_sha256": vote["answer_sha256"]}}


def build(plan):
    require(isinstance(plan, dict) and plan, "Thiếu phân tập theo SHA-256.")
    groups = {}
    for sample, rule in plan.items():
        require(re.fullmatch("[0-9a-f]{64}", sample) and isinstance(rule, dict)
                and set(rule) == {"family", "split"} and isinstance(rule["family"], str)
                and re.fullmatch("[a-z0-9][a-z0-9_-]{0,63}", rule["family"]) and rule["split"] in SPLITS,
                "Mỗi mã băm cần family viết thường và split hợp lệ.")
        require(groups.setdefault(rule["family"], rule["split"]) == rule["split"],
                "Một họ mẫu thuộc nhiều tập.")
    require(review_queue.DB.is_file(), "Chưa có phiếu do nhóm duyệt.")
    splits = {s: [] for s in SPLITS}
    included = set()
    seen = {}
    with closing(sqlite3.connect(review_queue.DB, timeout=5)) as db:
        db.execute("BEGIN")
        runs = [r[0] for r in db.execute("SELECT DISTINCT run FROM revisions ORDER BY run")]
        for run in runs:
            votes = review_queue.latest(db, run)
            ready = {k: v for k, v in votes.items() if v["state"] == "approved"}
            if not ready:
                continue
            current = {c["id"]: c for c in candidates(run).values()}
            require(ready.keys() <= current.keys(), "Nhật ký đã thay đổi sau khi duyệt.")
            for key, vote in sorted(ready.items()):
                card = current[key]
                sample = card["sample_sha256"]
                require(sample in plan, "Còn mẫu đã duyệt chưa được gán tập.")
                rule = plan[sample]
                row = approved(db, card, vote, rule["family"])
                prompt = row["prompt_sha256"]
                if prompt in seen:
                    require(seen[prompt] == (sample, row["completion"]), "Trùng yêu cầu khác nguồn hoặc đáp án.")
                    continue
                seen[prompt] = (sample, row["completion"])
                splits[rule["split"]].append(row)
                included.add(sample)
    require(included == plan.keys(), "Có mẫu trong kế hoạch chưa có phiếu được hai người duyệt.")
    validate_records(splits)
    return splits


def export(plan, destination):
    require(not destination.exists(), "Thư mục đích đã tồn tại. Hãy chọn thư mục mới.")
    splits = build(plan)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / "corpus"
        stage.mkdir()
        for name, rows in splits.items():
            # Preserve the original JSON field order for response-only encoding.
            (stage / (name + ".jsonl")).write_bytes(b"".join(
                json.dumps(row, ensure_ascii=False).encode() + b"\n" for row in rows))
        _, report = load_and_validate(stage)
        dump_json(stage / "manifest.json", {"plan": plan, "validation": report, "training_performed": False})
        stage.rename(destination)
    return report


def verify_export(path, splits):
    manifest = json.loads((path / "manifest.json").read_bytes())
    plan = json.loads(PLAN.read_bytes())
    require(plan == manifest["plan"] and splits == build(plan), "Dữ liệu khác nguồn hoặc phiếu đã cập nhật.")
    _, actual = load_and_validate(path)
    require(manifest["validation"] == actual, "Mã băm tệp xuất đã thay đổi.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="List registered runs and hashes locally")
    parser.add_argument("--new-version", action="store_true", help="Export to a new private subdirectory")
    args = parser.parse_args()
    if args.list:
        print(json.dumps(list_sources(), indent=2))
    else:
        target = DATA.with_name(DATA.name + "-" + uuid4().hex[:12]) if args.new_version else DATA
        try:
            summary = export(json.loads(PLAN.read_bytes()), target)
        except (OSError, ValueError) as err:
            parser.error(str(err))
        print(target.relative_to(ROOT))
        print(json.dumps(summary, indent=2))
