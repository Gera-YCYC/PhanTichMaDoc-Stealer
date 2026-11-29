"""Bind human reference units to one sample and to the saved content digest."""
from hashlib import sha256
import re

from stealer_agent.journal import canonical

LIMIT = 600
KINDS = {"behavior", "ioc", "attack", "observation"}


def check_text(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= LIMIT


def reference_units(link, form):
    if not isinstance(link, dict) or set(link) != {"sha256", "document", "mapping"}:
        raise ValueError("Thiếu đáp án, mã băm hoặc bảng đối chiếu.")
    doc = link["document"]
    if not isinstance(doc, dict) or set(doc) != {
        "format", "sample_sha256", "reviewer", "scope", "expected_verdict", "verdict_source", "units"
    } or doc["format"] != "stealerlab-reference/1":
        raise ValueError("Định dạng tệp đáp án không hợp lệ.")
    if (doc["sample_sha256"] != form["sample_sha256"] or not re.fullmatch("[0-9a-f]{64}", doc["sample_sha256"])
            or doc["expected_verdict"] not in ("malicious", "benign")
            or not all(check_text(doc[k]) for k in ("reviewer", "scope", "verdict_source"))):
        raise ValueError("Đáp án khác mẫu hoặc thiếu nguồn, phạm vi hay người lập.")
    units = doc["units"]
    if not isinstance(units, list) or len(units) > 200:
        raise ValueError("Danh sách mục đáp án không hợp lệ.")
    for index, unit in enumerate(units, 1):
        if (not isinstance(unit, dict) or set(unit) != {"id", "kind", "proposition", "source"}
                or unit["id"] != f"U{index}" or not isinstance(unit["kind"], str) or unit["kind"] not in KINDS
                or not all(check_text(unit[k]) for k in ("proposition", "source"))):
            raise ValueError(f"Mục U{index} thiếu nguồn hoặc sai định dạng.")
    if len({(u["kind"],u["proposition"].strip().casefold()) for u in units}) != len(units):
        raise ValueError("Có mục đáp án trùng nội dung.")
    if sha256(canonical(doc)).hexdigest() != link["sha256"]:
        raise ValueError("Nội dung đáp án khác mã SHA-256 đã chốt.")
    mapping = link["mapping"]
    ids = {r["claim_key"] for r in form["claims"]}
    if (not isinstance(mapping, dict) or not mapping.keys() <= {u["id"] for u in units}
            or any(not isinstance(v, str) or (v not in ids and v != "missed") for v in mapping.values())):
        raise ValueError("Mã mục hoặc mã câu đối chiếu không thuộc phiếu.")
    return units


def apply_reference(form, link):
    units = reference_units(link, form)
    reviewer = form["reference_review"]["reviewer"]
    doc = link["document"]
    form["verdicts"][0].update(expected=doc["expected_verdict"], truth_reference=doc["verdict_source"])
    form["reference_review"]["truth_reference"] = "sha256:" + link["sha256"]
    form["missed_ground_truth_items"] = [
        {"claim_key":u["id"], "kind":u["kind"], "actual":u["proposition"], "truth_reference":u["source"],
         "reviewer":reviewer, "sample_sha256":form["sample_sha256"]}
        for u in units if link["mapping"].get(u["id"]) == "missed"
    ]
    form["reference_set"] = link


def coverage(form):
    link = form["reference_set"]
    units = reference_units(link, form)
    doc = link["document"]
    verdict, = form["verdicts"]
    if (verdict["expected"] != doc["expected_verdict"] or verdict["truth_reference"] != doc["verdict_source"]
            or form["reference_review"]["truth_reference"] != "sha256:" + link["sha256"]):
        raise ValueError("Nhãn hoặc nguồn trên phiếu khác đáp án đã chốt.")
    mapping = link["mapping"]
    if len(mapping) != len(units):
        raise ValueError(f"Mới đối chiếu {len(mapping)}/{len(units)} mục đáp án.")
    claims = {c["claim_key"]:c for c in form["claims"]}
    omitted = []
    for u in units:
        target = mapping[u["id"]]
        if target == "missed":
            omitted.append({"claim_key":u["id"], "kind":u["kind"], "actual":u["proposition"],
                            "truth_reference":u["source"], "reviewer":form["reference_review"]["reviewer"],
                            "sample_sha256":form["sample_sha256"]})
        elif (claims[target]["label"] != "correct" or claims[target]["grounded"] is not True
              or not (claims[target].get("actual") or "").strip()):
            raise ValueError(f"{u['id']} cần một câu đã chấm Đúng, có dẫn chứng và ghi điều thực tế.")
    if omitted != form["missed_ground_truth_items"]:
        raise ValueError("Các mục bỏ sót khác bảng đối chiếu đáp án đã chốt.")
    total = len(units)
    covered = total-len(omitted)
    return {"sha256":link["sha256"], "total":total, "covered":covered, "missed":len(omitted),
            "ratio":covered/total if total else None}
