"""Bind an analyst-specified VM file to its digest, without accepting a verdict or a file upload."""
from contextlib import closing
from hashlib import sha256
import json
import re
import sqlite3

from .journal import canonical
from .security import check_sample_name

KIND = "unlabelled-vm-input"
IDENTITY_FIELDS = ("sha256", "size_bytes", "format", "is_dotnet", "pyinstaller_cookie_present")


def identity_fields(data):
    return {k: data[k] for k in IDENTITY_FIELDS if k in data}


def observed_identity(obs):
    """Read typed facts computed by the VM before pagination. Old single-page records remain readable."""
    facts = obs.get("identity_facts")
    if facts is None:
        if obs.get("page_count", 1) != 1:
            raise RuntimeError("Paged identify output lacks routing facts. Sync the VM tools before retrying.")
        try:
            facts = identity_fields(json.loads("".join(r["text"] for r in obs["lines"])))
        except (KeyError, TypeError, ValueError):
            return None
        if not facts:
            return None
    if (not isinstance(facts, dict) or facts.get("sha256") != obs["sample_sha256"]
            or type(facts.get("is_dotnet")) is not bool or type(facts.get("size_bytes")) is not int
            or facts["size_bytes"] < 0 or not isinstance(facts.get("format"), str)
            or type(facts.get("pyinstaller_cookie_present", False)) is not bool):
        raise RuntimeError("VM identify facts have inconsistent identity or types")
    return {"origin": "identify tool output, not an SLM conclusion", "evidence_id": obs["evidence_id"],
            "backend": obs["backend"], **identity_fields(facts)}


def records(root):
    path = root / "private/vm-inputs.sqlite3"
    if not path.is_file():
        return {}
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='inputs'").fetchone():
            return {}
        return {name: {"sha256": digest, "size_bytes": size, "branch": branch, "evidence_kind": KIND}
                for name, digest, size, branch in db.execute("SELECT name, digest, size, branch FROM inputs ORDER BY name")}


def register(root, request, vm, bundled):
    if set(request) != {"sample", "sha256"}:
        raise ValueError("Nhập tên tệp trong VM và SHA-256.")
    name = check_sample_name(request["sample"])
    expected = request["sha256"]
    if not isinstance(expected, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", expected):
        raise ValueError("SHA-256 cần đủ 64 ký tự hệ thập lục phân.")
    expected = expected.lower()
    if any(name.casefold() == key.casefold() for key in bundled):
        raise ValueError("Tên này thuộc danh mục có sẵn. Chọn tệp từ danh sách.")
    vm.inspect()
    obs = vm.call("identify", {"sample": name})
    if (obs.get("status") != "ok" or obs.get("sample") != name or obs.get("tool") != "identify"
            or obs.get("sample_sha256") != expected):
        raise ValueError("VM chưa xác nhận được tệp có đúng tên và SHA-256 đã nhập.")
    count = obs["page_count"]
    if type(count) is not int or not 1 <= count <= 30:
        raise ValueError("Kết quả nhận dạng vượt giới hạn trang.")
    rows = []
    for i in range(count):
        page = obs if i == 0 else vm.call("read_evidence", {"sample": name, "evidence_id": obs["evidence_id"], "page": i})
        if page.get("page") != i or any(page.get(k) != obs[k] for k in (
                "tool", "status", "sample", "sample_sha256", "evidence_id", "output_sha256", "page_count", "total_lines")):
            raise ValueError("Trang nhận dạng thuộc kết quả khác.")
        rows.extend(page["lines"])
    if ([r["line"] for r in rows] != list(range(1, obs["total_lines"] + 1))
            or sha256(canonical(rows)).hexdigest() != obs["output_sha256"]):
        raise ValueError("Các dòng nhận dạng khác nội dung VM đã băm.")
    facts = json.loads("".join(r["text"] for r in rows))
    if "identity_facts" in obs and obs["identity_facts"] != identity_fields(facts):
        raise ValueError("Dữ kiện định tuyến khác kết quả nhận dạng đầy đủ của VM.")
    if facts.get("sha256") != expected or type(facts.get("size_bytes")) is not int or facts["size_bytes"] <= 0:
        raise ValueError("Dữ kiện về tệp không khớp.")
    if facts.get("format") == "PE .NET" and facts.get("is_dotnet") is True:
        branch = ".NET"
    elif facts.get("format") == "PE" and facts.get("pyinstaller_cookie_present") is True:
        branch = "PE có dấu PyInstaller"
    else:
        raise ValueError("Chưa thấy định dạng PE .NET hoặc dấu PyInstaller trong tệp PE.")
    path = root / "private/vm-inputs.sqlite3"
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS inputs (name TEXT PRIMARY KEY COLLATE NOCASE, digest TEXT NOT NULL, "
                   "size INTEGER NOT NULL, branch TEXT NOT NULL, evidence TEXT NOT NULL)")
        receipt = {"evidence_id": obs["evidence_id"], "output_sha256": obs["output_sha256"], "pages": count,
                   "backend": obs["backend"], "facts": identity_fields(facts)}
        db.execute("INSERT OR IGNORE INTO inputs VALUES (?, ?, ?, ?, ?)",
                   (name, expected, facts["size_bytes"], branch, json.dumps(receipt)))
        saved = db.execute("SELECT name, digest, size, branch FROM inputs WHERE name=?", (name,)).fetchone()
        if saved != (name, expected, facts["size_bytes"], branch):
            raise ValueError("Tên này đã gắn với tệp khác. Dùng tên riêng cho phiên bản mới trong VM.")
    return {"sample": name, "sha256": expected, "bytes": facts["size_bytes"], "branch": branch}
