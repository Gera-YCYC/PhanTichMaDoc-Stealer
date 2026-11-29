"""Local human annotations on a verified, immutable run worksheet."""
from contextlib import closing
from copy import deepcopy
import json
import sqlite3

from eval.run_worksheet import grade, worksheet
from .cases import ROOT, trusted_report


DB = ROOT / "private/manual-review/web.sqlite3"
TEXT_LIMIT = 1200
ROW = {"label", "grounded", "reviewer", "truth_reference", "actual"}


def text_field(value, limit=TEXT_LIMIT):
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError("Ô văn bản quá dài hoặc sai kiểu.")
    return value.strip()


def require_keys(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("Dữ liệu chấm không đúng cấu trúc.")


def reconstruct(source, edits):
    require_keys(edits, {"claims","missed","reference","verdict"})
    form = deepcopy(source)
    rows = edits["claims"]
    ids = {r["claim_key"] for r in form["claims"]}
    if not isinstance(rows, dict) or not rows.keys() <= ids:
        raise ValueError("Nhận định không thuộc báo cáo đã chọn.")
    for row in form["claims"]:
        change = rows.get(row["claim_key"], {})
        if not isinstance(change, dict) or not change.keys() <= ROW:
            raise ValueError("Chỉ được sửa phần người chấm.")
        for key in ("reviewer","truth_reference","actual"):
            row[key] = text_field(change.get(key, ""))
        row["label"] = change.get("label")
        row["grounded"] = change.get("grounded")
        if (row["label"] not in (None, "correct", "incorrect", "unsupported")
                or type(row["grounded"]) not in (bool, type(None))):
            raise ValueError("Nhãn chấm hoặc lựa chọn dẫn chứng không hợp lệ.")
    seen = set(ids)
    if not isinstance(edits["missed"], list) or len(edits["missed"]) > 200:
        raise ValueError("Danh sách bỏ sót không hợp lệ.")
    for raw in edits["missed"]:
        require_keys(raw, {"claim_key","kind","actual","reviewer","truth_reference"})
        item = {k:text_field(v) for k,v in raw.items()}
        if not item["claim_key"] or item["claim_key"] in seen or item["kind"] not in ("ioc","attack","behavior"):
            raise ValueError("Mục bỏ sót cần mã riêng và loại nhận định.")
        seen.add(item["claim_key"])
        form["missed_ground_truth_items"].append({**item, "sample_sha256":source["sample_sha256"]})
    ref = edits["reference"]
    require_keys(ref, {"complete","reviewer","truth_reference"})
    if type(ref["complete"]) is not bool:
        raise ValueError("Trạng thái đối chiếu đáp án không hợp lệ.")
    form["reference_review"] = {"complete":ref["complete"], "reviewer":text_field(ref["reviewer"]),
                                "truth_reference":text_field(ref["truth_reference"])}
    verdict = edits["verdict"]
    require_keys(verdict, {"expected","truth_reference"})
    if verdict["expected"] not in (None, "benign", "malicious"):
        raise ValueError("Nhãn đối chiếu verdict không hợp lệ.")
    form["verdicts"][0].update(expected=verdict["expected"], truth_reference=text_field(verdict["truth_reference"]))
    return form


def response(form, source, rev):
    score = None
    try:
        if not all(r.get("actual") for r in form["claims"] + form["missed_ground_truth_items"]):
            raise ValueError("Cần ghi điều thực tế đối chiếu cho từng câu và từng mục bỏ sót.")
        score = grade(form, source)
        pending = ""
    except ValueError as exc:
        pending = str(exc)
    return {"form":form, "revision":rev, "score":score, "pending":pending}


def verified_source(run, stage):
    report = trusted_report(run)
    source = worksheet(run, stage)
    if source["sample_sha256"] != report["sample_sha256"]:
        raise ValueError("Mẫu trong nhật ký khác mẫu của báo cáo được chọn.")
    return source


def load_sheet(run, stage):
    source = verified_source(run, stage)
    if DB.is_file():
        with closing(sqlite3.connect(DB)) as db:
            # A concurrent first save can have opened the file before creating its table.
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='sheets'").fetchone():
                entry = db.execute("SELECT revision, tip, edits FROM sheets WHERE run=? AND stage=?",
                                   (run, stage)).fetchone()
                if entry:
                    if entry[1] != source["journal_tip"]:
                        raise ValueError("Nhật ký khác phiên bản lúc lưu phiếu.")
                    return response(reconstruct(source, json.loads(entry[2])), source, entry[0])
    return response(source, source, 0)


def save_sheet(data):
    require_keys(data, {"run","stage","revision","tip","edits"})
    run, stage, rev = data["run"], data["stage"], data["revision"]
    source = verified_source(run, stage)
    if source["journal_tip"] != data["tip"] or type(rev) is not int or rev < 0:
        raise ValueError("Phiên bản báo cáo hoặc số lần lưu không hợp lệ.")
    form = reconstruct(source, data["edits"])
    payload = json.dumps(data["edits"], ensure_ascii=False, sort_keys=True)
    DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB, timeout=5)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS sheets (run TEXT, stage TEXT, revision INTEGER, "
                   "tip TEXT, edits TEXT, PRIMARY KEY(run, stage))")
        entry = db.execute("SELECT revision, tip, edits FROM sheets WHERE run=? AND stage=?", (run,stage)).fetchone()
        if entry and entry[1] != data["tip"]:
            raise ValueError("Phiếu đã thuộc phiên bản nhật ký khác.")
        if entry and entry[2] == payload:
            return response(form, source, entry[0])
        if rev != (entry[0] if entry else 0):
            raise ValueError("Một cửa sổ khác đã lưu phiếu. Tải lại phiếu trước khi chỉnh tiếp.")
        db.execute("INSERT OR REPLACE INTO sheets VALUES (?, ?, ?, ?, ?)", (run,stage,rev+1,data["tip"],payload))
    return response(form, source, rev+1)
