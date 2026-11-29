"""Measure the selected run and the next two attempts on the same registered file."""
import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json

from eval.stability import claim_key
from lab_web.cases import ROOT, RUN, read, samples
from stealer_agent.journal import canonical, dump_json, verified_entries

PUBLIC = ROOT / "deliverables/real-demo-evidence/consecutive-runs.json"
EXAMPLES = {
    "20261128T073934_730537f9": "PythonStealer · ba báo cáo hoàn tất",
    "20261128T085636_4eaac445": "PythonStealer · một lượt dừng sớm",
    "20261128T001144_4a8326ca": "AgentTesla · đổi cấu hình giữa ba lượt",
    "20261129T061320_259e32c5": "Instaloader · tệp đối chứng PyInstaller",
}


def digest(value):
    return sha256(canonical(value)).hexdigest()


def started(path):
    with path.open("rb") as stream:
        first = next(verified_entries(stream), None)
    if not first or first["event"] != "run_started":
        raise ValueError("Nhật ký thiếu sự kiện mở lượt.")
    return first


def selected(base, anchor, registered):
    if not isinstance(anchor, str) or not RUN.fullmatch(anchor):
        raise ValueError("Mã lượt không hợp lệ.")
    first = started(base / anchor / "events.jsonl")
    name = first["sample"]
    if name not in registered:
        raise ValueError("Tệp đầu vào chưa có trong danh mục.")
    sample_hash = registered[name]["sha256"]
    since = (datetime.fromisoformat(first["timestamp"]), anchor)
    attempts = []
    for folder in sorted(base.iterdir(), key=lambda p: p.name):
        if not RUN.fullmatch(folder.name) or folder.name[:15] < anchor[:15]:
            continue
        if len(attempts) >= 3 and folder.name[:15] > attempts[-1][1].parent.name[:15]:
            break
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError("Thư mục nhật ký không hợp lệ.")
        path = folder / "events.jsonl"
        entry = started(path)
        order = (datetime.fromisoformat(entry["timestamp"]), folder.name)
        if order < since:
            continue
        if entry["sample"] == name or entry["config"].get("expected_sample_sha256") == sample_hash:
            attempts.append((order, path))
    paths = [path for _, path in sorted(attempts)[:3]]
    if not paths or paths[0].parent.name != anchor:
        raise ValueError("Thứ tự lượt trong lịch sử không khớp.")
    return sample_hash, paths


def excerpt(lines, eid, start, end):
    try:
        return "\n".join(lines[eid, i] for i in range(start, end + 1))
    except KeyError:
        return None


def measure(path, expected):
    terminal = manifest = model = vm = None
    source_tools = {}
    raw_lines, visible_lines = {}, {}
    raw_claims = []
    with path.open("rb") as stream:
        events = iter(verified_entries(stream))
        first = next(events)
        for event in events:
            if terminal is not None:
                raise ValueError("Có sự kiện sau khi kết thúc.")
            kind = event["event"]
            if kind == "source_version":
                if manifest or not event["files"] or digest(event["files"]) != event["manifest_sha256"]:
                    raise ValueError("Danh sách mã nguồn khác hash đã ghi.")
                manifest = event["manifest_sha256"]
            elif kind == "preflight":
                if vm is not None:
                    raise ValueError("Lặp thông tin kiểm tra đầu lượt.")
                vm = event["vm"]
                model = event["model"].get("digest")
            elif kind == "observation":
                obs = event["raw"]
                if obs["sample"] != first["sample"] or obs["sample_sha256"] != expected:
                    raise ValueError("Quan sát công cụ thuộc tệp khác.")
                if obs["status"] == "ok":
                    key = obs["evidence_id"]
                    source = (obs["tool"], obs["output_sha256"])
                    if source_tools.setdefault(key, source) != source:
                        raise ValueError("Một mã chứng cứ trỏ đến hai đầu ra công cụ.")
                    shown = event["model_visible"]
                    if any(obs[k] != shown[k] for k in ("tool", "sample_sha256", "evidence_id", "output_sha256")):
                        raise ValueError("Dòng cho model thuộc kết quả công cụ khác.")
                    for lines, page in ((raw_lines, obs), (visible_lines, shown)):
                        for item in page["lines"]:
                            position = (key, item["line"])
                            if lines.setdefault(position, item["text"]) != item["text"]:
                                raise ValueError("Nội dung cùng vị trí thay đổi trong một lượt.")
            elif kind == "run_finished":
                terminal = event
    run = path.parent.name
    row = {"run": run, "started": first["timestamp"], "sample": first["sample"],
           "config": digest(first["config"]), "source": manifest, "model": model,
           "vm": digest([vm["protocol"], vm["lab_id"], vm["tools"]]) if vm else None,
           "isolated": bool(vm and vm.get("environment") == "vm" and all(
               vm["isolation"]["checks"].get(k) is True for k in ("vm_hardware", "no_default_gateway"))),
           "status": "no_terminal_event", "journal_tip": None, "verdict": None, "claims": []}
    if not terminal:
        return row
    report = terminal["result"]
    if (report != read(path.with_name("report.private.json")) or report["run_id"] != run
            or report["sample"] != first["sample"] or report["model"].get("digest") != model
            or report["sample_sha256"] not in (None, expected)):
        raise ValueError("Báo cáo đã lưu khác nhật ký hoặc đầu vào.")
    if report["status"].startswith("completed") and report["sample_sha256"] != expected:
        raise ValueError("Lượt hoàn tất thiếu SHA-256 đã xác minh.")
    for claim in report["analysis"]["claims"]:
        spans = []
        for ref in claim["evidence"]:
            eid, start = ref["evidence_id"], ref["line"]
            end = ref.get("end_line", start)
            if type(start) is not int or type(end) is not int or not 1 <= start <= end:
                raise ValueError("Khoảng dòng dẫn chứng không hợp lệ.")
            tool, output = source_tools[eid]
            raw = excerpt(raw_lines, eid, start, end)
            shown = excerpt(visible_lines, eid, start, end)
            origin = "raw" if raw == ref["quote"] else "model_view" if shown == ref["quote"] else "unverified"
            spans.append({"output_span": digest([tool, output, start, end]),
                          "raw_span": digest([tool, start, end, raw]) if raw is not None else None,
                          "quote_match": origin})
        raw_claims.append({"id": claim["id"], "kind": claim["kind"], "key": digest(claim_key(claim)),
                           "spans": spans})
    row.update(status=report["status"], journal_tip=terminal["sha256"], verdict=report["analysis"]["verdict"],
               claims=raw_claims)
    return row


def overlap(sets):
    common, union = set.intersection(*sets), set.union(*sets)
    return {"common": len(common), "union": len(union), "ratio": len(common) / len(union) if union else None}


def compare(rows):
    if not 1 <= len(rows) <= 3 or len({r["run"] for r in rows}) != len(rows):
        raise ValueError("Cần từ một tới ba lượt khác nhau.")
    reasons = []
    if len(rows) < 3:
        reasons.append("Chưa ghi đủ ba lần thử từ lượt đã chọn.")
    if any(not r["status"].startswith("completed") for r in rows):
        reasons.append("Có lượt chưa ghi báo cáo hoàn tất.")
    if any(not r["isolated"] for r in rows):
        reasons.append("Thiếu xác nhận VM và mạng cô lập.")
    for key, label in (("model", "trọng số model"), ("source", "mã nguồn"), ("config", "cấu hình"),
                       ("vm", "danh mục công cụ hoặc danh tính VM")):
        values = {r[key] for r in rows}
        if len(values) > 1 or None in values:
            reasons.append("Khác hoặc thiếu " + label + ".")
    if reasons:
        return {"reasons": reasons, "score": None}
    group = {}
    by_claim = [{}, {}, {}]
    for i, r in enumerate(rows):
        for c in r["claims"]:
            entry = group.setdefault(c["key"], {"kind": c["kind"], "ids": [[], [], []]})
            entry["ids"][i].append(c["id"])
            cited = by_claim[i].setdefault(c["key"], set())
            cited.update(s["raw_span"] for s in c["spans"])
    linked = Counter()
    for key, entry in group.items():
        if all(entry["ids"]):
            spans = [run[key] for run in by_claim]
            reliable = all(None not in s and s for s in spans)
            entry["shared_raw"] = len(set.intersection(*spans)) if reliable else None
            linked["unavailable" if not reliable else "shared" if entry["shared_raw"] else "different"] += 1
    counts = Counter(sum(bool(ids) for ids in v["ids"]) for v in group.values())
    mentions = [[s for c in r["claims"] for s in c["spans"]] for r in rows]
    raw_spans = [{s["raw_span"] for s in spans} for spans in mentions]
    return {"reasons": [], "score": {
        "claims": overlap([{c["key"] for c in r["claims"]} for r in rows]),
        "output_spans": overlap([{s["output_span"] for s in spans} for spans in mentions]),
        "raw_spans": overlap(raw_spans) if all(None not in items for items in raw_spans) else None,
        "quote_matches": dict(Counter(s["quote_match"] for spans in mentions for s in spans)),
        "verdict_agreement": len({r["verdict"] for r in rows}) == 1,
        "frequency": [counts[n] for n in (1, 2, 3)],
        "stable_claim_evidence": {k: linked[k] for k in ("shared", "different", "unavailable")},
        "membership": list(group.values())}}


def series(anchor):
    sample_hash, paths = selected(ROOT / "runs", anchor, samples())
    rows = [measure(p, sample_hash) for p in paths]
    return {"sample_sha256": sample_hash, "attempts": rows, **compare(rows)}


def web_result(result):
    corpus = read(ROOT / "eval/corpora/real-yara-development-v3.json")["corpora"]
    refs = {("malicious" if item["positive"] else "benign")
            for part in corpus.values() for item in part if item["sha256"] == result["sample_sha256"]}
    releases = read(ROOT / "eval/corpora/release-controls-v1.json")["samples"]
    refs.update(item["expected_verdict"] for item in releases.values() if item["sha256"] == result["sample_sha256"])
    if len(refs) > 1:
        raise ValueError("Các danh mục gán nhãn khác nhau cho cùng SHA-256.")
    expected = next(iter(refs), None)
    correct = sum(r["verdict"] == expected for r in result["attempts"]) if expected and result["score"] else None
    return {**result, "expected": expected, "correct_verdicts": correct, "attempts": [
        {**{k: v for k, v in row.items() if k != "claims"}, "claim_count": len(row["claims"])}
        for row in result["attempts"]]}


def read_examples():
    data = read(PUBLIC)
    if set(data) != set(EXAMPLES):
        raise ValueError("Danh mục bộ ba đã thay đổi.")
    examples = {}
    for anchor, label in EXAMPLES.items():
        item = data[anchor]
        rows = item["attempts"]
        if (len(rows) != 3 or rows[0]["run"] != anchor or not all(r["journal_tip"] for r in rows)
                or [r["started"] for r in rows] != sorted(r["started"] for r in rows)):
            raise ValueError("Thiếu lượt hoặc thứ tự nhật ký khác.")
        examples[anchor] = {"label": label, **web_result({**item, **compare(rows)})}
    return examples


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("anchor", nargs="?", help="Start of a local series")
    mode.add_argument("--collect", action="store_true")
    mode.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    if args.anchor:
        print(json.dumps(web_result(series(args.anchor)), ensure_ascii=True, indent=2))
    else:
        if args.collect or args.verify_private:
            captured = {}
            for anchor in EXAMPLES:
                result = series(anchor)
                captured[anchor] = {k: result[k] for k in ("sample_sha256", "attempts")}
            if args.collect and not PUBLIC.exists():
                dump_json(PUBLIC, captured)
            if read(PUBLIC) != captured:
                raise ValueError("Bản công bố khác nhật ký thật.")
        for anchor, item in read_examples().items():
            print(anchor, json.dumps(item["score"]["claims"] if item["score"] else item["reasons"]))
