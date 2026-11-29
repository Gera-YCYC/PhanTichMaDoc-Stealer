"""Reconcile the channel and filename views with a fixed set of completed investigations."""

import argparse
import ast
import re
from collections import Counter
from hashlib import sha256

from eval.processed_write_study import BASE, RUN
from lab_web.cases import ROOT, case, read, records_for
from stealer_agent.journal import dump_json
from stealer_agent.operation_assertions import APIS
from stealer_agent.writer_destinations import call_literal, statement

PUBLIC = BASE / "static-trace-review.json"
REFERENCE = ROOT / "eval/adjudications/joesandbox-1415727.json"


def basename_hash(value):
    return sha256(value.casefold().encode("ascii")).hexdigest()


def observed_names(run, check):
    rows = records_for(run)[check["evidence_id"]]["line_map"]
    definition = statement(rows[check["definition"]], header=True)
    opening = statement(rows[check["open"]], header=True)
    tail = opening.items[0].context_expr.args[0].right.values[-1]
    suffix = tail.value if isinstance(tail, ast.Constant) else ""
    names = []
    for n in [check["first"], *(c["line"] for c in check["calls"])]:
        literal = call_literal(rows[n], definition, check["argument_position"] - 1)
        if literal is None:
            raise ValueError("Thiếu đối số tên tại vị trí đã kiểm.")
        names.append({"line": n, "basename_sha256": basename_hash(literal + suffix)})
    return names


def roster():
    batch = read(BASE / "web-current-batch.json")["runs"]
    return {**{r["run_id"]: r for r in batch}, RUN: None}


def collect():
    rows = []
    for run in roster():
        view = case(run)
        journal = ROOT / "runs" / run / "events.jsonl"
        review = view["writer_destination_review"]
        rows.append(
            {
                "run": run,
                "sample": view["sample"],
                "sha256": view["sha"],
                "verdict": view["verdict"],
                "journal_sha256": sha256(journal.read_bytes()).hexdigest(),
                "channel_evidence": view["channel_evidence"],
                "writer_check": review["check"] if review else None,
                "writer_origin": review["origin"] if review else None,
                "observed_names": observed_names(run, review["check"])
                if review
                else [],
            }
        )
    return rows


def verify(rows):
    runs = roster()
    if [row["run"] for row in rows] != list(runs):
        raise ValueError(
            "Danh sách lượt khác ba lượt cùng phiên bản và lượt kiểm liên kết Python."
        )
    for row in rows:
        run = row["run"]
        public = read(BASE / f"web-{run}.json")
        if any(
            public[k] != row[k]
            for k in ("sample", "sha256", "verdict", "journal_sha256")
        ):
            raise ValueError("Định danh mẫu, verdict hoặc nhật ký khác hồ sơ gốc.")
        edges = {e["id"]: e for e in public["terminal_edges"]}
        coords = {
            (c["eid"], c["line"], c["end"])
            for key in ("message-send", "send-response")
            for c in edges[key]["coordinates"]
        }
        channels = row["channel_evidence"]
        for call in channels["calls"]:
            if (
                call["operation"] not in {"file_upload", "smtp_send"}
                or call["api"] != APIS[call["operation"]]
            ):
                raise ValueError("API ngoài phạm vi biên nhận.")
            end = call["refs"][-1]
            if (end["eid"], end["line"], end["end"]) not in coords:
                raise ValueError("Vị trí lời gọi khác bản đồ kết thúc lượt.")
        if batch := runs[run]:
            counts = batch["typed_operations"]["counts_by_operation"]
            observed = Counter(c["operation"] for c in channels["calls"])
            if any(
                observed[k] != counts.get(k, 0) for k in ("file_upload", "smtp_send")
            ):
                raise ValueError("Số lời gọi khác biên nhận VM đã công bố.")
            shapes = [
                {k: v for k, v in s.items() if k != "line_in_returned_pages"}
                for s in channels["configurations"]
            ]
            if shapes != batch["tool_channel_shapes"]:
                raise ValueError("Chỉ dấu cấu hình khác biên nhận VM.")
        check = row["writer_check"]
        path = edges["write-archive"].get("path_check")
        if bool(check) != bool(path) or bool(check) != bool(row["writer_origin"]):
            raise ValueError("Phép so tên cần chứng cứ đích ghi từ lượt đã lưu.")
        if check:
            covered = {
                n
                for lo, hi, digest in path["spans"]
                if digest == check["output_sha256"]
                for n in range(lo, hi + 1)
            }
            if (
                edges["write-archive"]["status"] != "partial"
                or path["unresolved"] != "file_presence_at_archive_time"
                or row["writer_origin"] != "journal_replay"
                or check["method"] != "writer-basename/1"
                or not re.fullmatch("[a-f0-9]{64}", check["rows_sha256"])
                or not {
                    check[k] for k in ("definition", "open", "first", "archive_call")
                }
                <= covered
            ):
                raise ValueError("Phạm vi so đối số khác biên nhận đường dẫn.")
            lines = [c["line"] for c in check["calls"]]
            if (
                lines != sorted(set(lines))
                or any(not check["first"] < n < check["archive_call"] for n in lines)
                or any(type(c["same_basename"]) is not bool for c in check["calls"])
            ):
                raise ValueError("Bảng so từng lời gọi không hợp lệ.")
            if [n["line"] for n in row["observed_names"]] != [
                check["first"],
                *lines,
            ] or any(
                not re.fullmatch("[a-f0-9]{64}", n["basename_sha256"])
                for n in row["observed_names"]
            ):
                raise ValueError("Thiếu mã băm phần tên tệp của một lời gọi.")
        elif row["observed_names"]:
            raise ValueError("Thiếu chứng cứ đường dẫn cho phần tên tệp.")
    return rows


def archive_comparison(row):
    reference = read(REFERENCE)
    if row["sha256"] != reference["sample_sha256"] or not row["observed_names"]:
        return None
    visible = {basename_hash(name) for name in reference["visible_member_basenames"]}
    return {
        "report": reference["report"],
        "archive_bytes": reference["archive_bytes"],
        "archive_sha256": reference["archive_sha256"],
        "rows": [
            {"line": n["line"], "in_preview": n["basename_sha256"] in visible}
            for n in row["observed_names"]
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--collect", action="store_true")
    mode.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    rows = verify(collect() if args.collect else read(PUBLIC))
    if args.collect:
        dump_json(PUBLIC, rows)
    if args.verify_private and collect() != rows:
        raise ValueError("Chiếu lại các nhật ký cho kết quả khác.")
    for row in rows:
        data = row["channel_evidence"]
        print(
            row["run"],
            row["sample"],
            "send sites:",
            len(data["calls"]),
            "channel shapes:",
            len(data["configurations"]),
            "filename comparisons:",
            len((row["writer_check"] or {}).get("calls", [])),
        )
        if comparison := archive_comparison(row):
            matches = sum(n["in_preview"] for n in comparison["rows"])
            print(
                "Joe Sandbox",
                comparison["report"],
                "names present in the ZIP preview:",
                matches,
                "/",
                len(comparison["rows"]),
            )
