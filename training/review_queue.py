"""Two-person local review for grounded answers. The historical model decision stays hidden."""
from contextlib import closing
import json
import re
import sqlite3
import unicodedata

from lab_web.cases import ROOT
from stealer_agent.journal import utc_now
from training.review_cards import candidates, digest, require, sensitive


DB = ROOT / "private/manual-review/qwen-cards.sqlite3"


def reviewer_id(text):
    require(isinstance(text, str), "Nhập mã thành viên.")
    name = unicodedata.normalize("NFKC", text).strip().casefold()
    require(re.fullmatch(r"[\w.-]{2,48}", name) and not sensitive(name), "Dùng mã thành viên dài 2–48 ký tự.")
    return name


def latest(db, run):
    rows = db.execute("SELECT payload FROM revisions WHERE run=? ORDER BY revision", (run,))
    records = (json.loads(row[0]) for row in rows)
    return {record["id"]: record for record in records}


def decisions(run):
    if not DB.is_file():
        return {}
    with closing(sqlite3.connect(DB)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='revisions'").fetchone():
            return {}
        return latest(db, run)


def display(cards, stored):
    public = []
    for card in cards.values():
        if card["excluded"]:
            continue
        payload = json.loads(card["prompt_messages"][-1]["content"])
        prior = stored.get(card["id"])
        public.append({"id": card["id"], "claim": card["claim_id"], "text": payload["claim"],
                       "fields": {k: v for k, v in payload.items() if k not in {"claim", "code", "parser_operations"}},
                       "code": payload["code"], "operations": payload.get("parser_operations", []),
                       "system": card["prompt_messages"][0]["content"],
                       "decision": prior, "revision": prior["revision"] if prior else 0})
    return {"cards": public, "excluded": len(cards) - len(public), "total": len(cards)}


def read_queue(run):
    return display(candidates(run), decisions(run))


def next_vote(data, previous):
    """A revision clears earlier approval. A second reader signs the exact version displayed."""
    actor = reviewer_id(data["reviewer"])
    answer = data["answer"]
    require(isinstance(answer, dict) and set(answer) == {"reason", "supported"}
            and type(answer["supported"]) is bool and isinstance(answer["reason"], str)
            and 1 <= len(answer["reason"].strip()) <= 400 and answer["reason"] == answer["reason"].strip()
            and not sensitive(answer),
            "Chọn kết quả và ghi căn cứ đã che thông tin riêng, tối đa 400 ký tự.")
    require(data["checked"] is True, "Cần kiểm chứng nguồn và dữ liệu nhạy cảm trước khi lưu.")
    operation = data["operation"]
    if operation == "propose":
        require(not previous or previous["answer"] != answer, "Câu này đã có bản nháp giống hệt.")
        reviewers = [actor]
        state = "pending"
    else:
        require(previous and previous["state"] == "pending" and previous["answer"] == answer
                and operation in ("approve", "dispute"), "Cần đọc lại đúng bản nháp đang chờ.")
        require(actor not in previous["reviewers"], "Cần một thành viên khác kiểm tra bản nháp.")
        reviewers = previous["reviewers"] + [actor]
        state = "approved" if operation == "approve" else "disputed"
    return {"id": data["id"], "revision": data["revision"] + 1, "state": state,
            "reviewers": reviewers, "answer": answer, "answer_sha256": digest(answer), "updated": utc_now()}


def save(data):
    require(set(data) == {"run", "id", "reviewer", "revision", "operation", "answer", "checked"}
            and type(data["revision"]) is int and isinstance(data["id"], str), "Phiếu thiếu thông tin.")
    run = data["run"]
    cards = candidates(run)
    require(any(row["id"] == data["id"] and not row["excluded"] for row in cards.values()),
            "Phiếu không khớp nguồn hoặc cần che dữ liệu.")
    DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB, timeout=5)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS revisions(run TEXT, id TEXT, revision INTEGER, payload TEXT, "
                   "PRIMARY KEY(run, id, revision))")
        stored = latest(db, run)
        previous = stored.get(data["id"])
        require((previous["revision"] if previous else 0) == data["revision"],
                "Phiếu đã thay đổi ở cửa sổ khác. Tải lại để đối chiếu.")
        vote = next_vote(data, previous)
        db.execute("INSERT INTO revisions VALUES (?, ?, ?, ?)",
                   (run, vote["id"], vote["revision"], json.dumps(vote, ensure_ascii=False)))
        stored[vote["id"]] = vote
    return display(cards, stored)
