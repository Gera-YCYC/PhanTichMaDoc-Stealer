"""Loopback UI. Browser inputs never become commands, paths or arbitrary VM actions."""

import argparse
from datetime import datetime, timezone
import json
from hashlib import sha256
import os
import re
import secrets
import sqlite3
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from . import unfinished
from .cases import ROOT, case, directory, history, read, samples
from stealer_agent.transport import OllamaClient, ToolClient
from stealer_agent.telemetry import available_memory_bytes

CFG = "config/host.web.example.json"
TOKEN_FILE = "config/lab.token"
STATIC = Path(__file__).with_name("static")
LOCK = threading.Lock()
JOB = {"active": False, "lines": []}
KEY = secrets.token_urlsafe(32)


def training_record():
    folder = ROOT / "training/experiments/20261127T153436999877Z"
    receipt = read(folder / "receipt.json")
    for file, field in [(folder / "model.json", "model_sha256"),
                        (ROOT / "vm_tools/code_ranker.json", "model_sha256"),
                        (ROOT / "training/corpus/code-reference-v1.json", "dataset_sha256"),
                        (ROOT / "training/train_ranker.py", "trainer_sha256")]:
        if sha256(file.read_bytes()).hexdigest() != receipt[field]:
            raise ValueError("Hash của hồ sơ huấn luyện không khớp.")
    config = read(folder / "config.json")
    loss = read(folder / "loss.json")
    if [item["epoch"] for item in loss] != list(range(config["epochs"] + 1)):
        raise ValueError("Chuỗi bước train bị thiếu.")
    from scripts.compare_ranker_runs import reviewed_metrics
    base = ROOT / "deliverables/real-demo-evidence"
    pair = read(base / "agenttesla-ranker-ablation.json")
    before, after = pair["before"], pair["after"]
    if (before["run_id"] == after["run_id"] or before["backend_ranker_sha256"] is not None
            or after["backend_ranker_sha256"] != receipt["model_sha256"]
            or any(before[k] != after[k] for k in ("sample_sha256", "shared_config_sha256", "source_manifest_sha256", "model_digest"))
            or before["source_review"]["reference_sha256"] != after["source_review"]["reference_sha256"]):
        raise ValueError("Điều kiện đối chứng của hai lượt xếp hạng khác nhau.")
    comparison = []
    for arm in (before, after):
        grades = reviewed_metrics(arm, base, verify_private=False)
        if grades != arm["source_review"]:
            raise ValueError("Điểm của lượt xếp hạng khác hồ sơ nguồn.")
        comparison.append({"run": arm["run_id"], "verdict": arm["verdict"], "searches": arm["code_searches"],
                           "hits": arm["nonempty_code_searches"], "tools": arm["metrics"]["tool_calls"],
                           "seconds": arm["metrics"]["elapsed_s"], "score": grades["after_filter"]})
    return {"run": receipt["run_id"], "comparison": comparison, "config": config, "metrics":receipt["metrics"],
            "model_sha256": receipt["model_sha256"], "dataset_sha256": receipt["dataset_sha256"],
            "loss_start":loss[0]["train_binary_cross_entropy_plus_l2"],
            "loss_end":loss[-1]["train_binary_cross_entropy_plus_l2"]}


def token():
    return (ROOT / TOKEN_FILE).read_text(encoding="utf-8-sig").strip()


def health():
    cfg = {**read(ROOT / CFG), "timeout_s": 10 if TOKEN_FILE.startswith("private/win10/") else 3}
    result = {"model": cfg["model"], "ollama": False, "vm": False, "tools": [],
              "free_host_bytes": available_memory_bytes(),
              "memory_floor_bytes": cfg.get("minimum_free_ram_mb", 256) * 1024 * 1024}
    try:
        info = OllamaClient(cfg).inspect()
        result.update(ollama=True, digest=info["digest"])
    except (OSError, ValueError, RuntimeError):
        pass
    try:
        vm = ToolClient(cfg, token()).inspect()
        result.update(
            vm=True,
            tools=sorted(
                k for k, v in vm["tools"].items() if v.get("available") is True
            ),
        )
    except (OSError, ValueError, RuntimeError):
        pass
    return result


def live_progress(run, sample):
    """Count dispatched requests from the current job only, ignoring an unfinished last line."""
    entries, _ = unfinished.snapshot(directory(run) / "events.jsonl")
    first = next(entries, None)
    if not first:
        return None
    if first["event"] != "run_started" or first["sample"] != sample:
        raise ValueError("Nhật ký không khớp với mẫu đang chạy.")
    started = datetime.fromisoformat(first["timestamp"])
    calls = models = 0
    for event in entries:
        if event["event"] == "run_finished":
            result = event["result"]
            if result["run_id"] != run or result["sample"] != sample:
                raise ValueError("Báo cáo không khớp mã lượt.")
            return {k: result["metrics"][k] for k in ("tool_calls", "model_calls", "elapsed_s")}
        if event["event"] == "sample_binding" and event["run"] != run:
            raise ValueError("Nhật ký không khớp mã lượt.")
        calls += event["event"] == "action_dispatched"
        models += event["event"] == "model_request"
    elapsed = (datetime.now(timezone.utc) - started).total_seconds()
    return {"tool_calls": calls, "model_calls": models, "elapsed_s": max(0, int(elapsed))}


def reserve(kind):
    with LOCK:
        if JOB["active"]:
            raise ValueError("Có tác vụ đang chạy. Chờ tác vụ hiện tại hoàn tất.")
        JOB.clear()
        JOB.update(kind=kind, active=True, lines=[], run=None, error=None)


def start(kind, sample, fresh_context=False, consensus_ranker=False):
    if type(fresh_context) is not bool or (fresh_context and kind != "analyze"):
        raise ValueError("Chế độ tìm thêm chỉ áp dụng cho lượt điều tra.")
    if type(consensus_ranker) is not bool or (consensus_ranker and (kind != "analyze" or fresh_context)):
        raise ValueError("Chọn một chế độ xếp hạng cho lượt điều tra.")
    if sample not in samples() or kind not in ("analyze", "yara"):
        raise ValueError("Lựa chọn không hợp lệ.")
    key = token()
    reserve(kind)
    with LOCK:
        JOB["sample"] = sample if kind == "analyze" else "real-v3"

    def work():
        ok = False
        failure = "Lượt chạy chưa hoàn tất. Kiểm tra trạng thái lab và nhật ký."
        try:
            if kind == "analyze":
                args = [
                    "agent_react.py",
                    "--config",
                    CFG,
                    "--sample",
                    sample,
                    "--public-demo",
                    "--live",
                    "--with-yara",
                ]
                if fresh_context:
                    args.append("--fresh-context")
                if consensus_ranker:
                    args.append("--consensus-ranker")
            else:
                args = [
                    "-m",
                    "stealer_agent.yara_corpus",
                    "--config",
                    CFG,
                    "--profile",
                    "real-v3",
                    "--manifest",
                    "eval/corpora/real-yara-development-v3.json",
                ]
            with subprocess.Popen(
                [sys.executable, "-u", *args],
                cwd=ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf8",
                errors="replace",
                env={
                    **os.environ,
                    "PYTHONIOENCODING": "utf-8",
                    "STEALER_LAB_TOKEN": key,
                },
            ) as child:
                for raw in child.stdout:
                    line = raw.strip()
                    if kind == "analyze" and line.startswith("[LIMIT] RAM:"):
                        failure = "Lượt chạy đã dừng khi RAM trống thấp hơn ngưỡng của lab. Nhật ký giữ các bước đã thực hiện."
                    with LOCK:
                        if line.startswith("[RUN]"):
                            JOB["run"] = Path(line.rsplit(" | ", 1)[-1]).name
                        if line.startswith(
                            (
                                "[RUN]",
                                "[STEP",
                                "[GAP",
                                "[YARA]",
                                "[READY]",
                                "[DONE]",
                                "[LIMIT]",
                                "[REPORT]",
                                "[REVIEW]",
                                "[ERROR]",
                            )
                        ):
                            JOB["lines"].append(
                                "Mở lượt " + str(JOB["run"])
                                if line.startswith("[RUN]")
                                else line[:220]
                            )
                        if kind == "yara" and line.startswith("{"):
                            result = json.loads(line)
                            folder = Path(result.get("run_directory", "")).resolve()
                            if folder.parent == ROOT / "runs" and re.fullmatch(
                                r"yara_real_[0-9a-f]{12}", folder.name
                            ):
                                JOB["yara_run"] = folder.name
                ok = child.wait() == 0
        finally:
            with LOCK:
                JOB.update(
                    active=False,
                    error=None
                    if ok
                    else failure,
                )

    threading.Thread(target=work, daemon=False).start()


def yara_history():
    from .yara_view import attempts

    rows = []
    for p in sorted(
        (ROOT / "runs").glob("yara_real_*/summary.private.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    ):
        r = read(p)
        if r.get("profile") != "real-v3":
            continue
        frozen = p.parent / "generated.yar"
        rule_text = None
        if frozen.is_file() and frozen.stat().st_size <= 6000:
            rule = frozen.read_text(encoding="utf8")
            if sha256(rule.encode()).hexdigest() == (r.get("development") or {}).get(
                "rule_sha256"
            ):
                rule_text = rule
        rows.append(
            {
                "run": p.parent.name,
                "status": r.get("status"),
                "model": r.get("model"),
                "rules": r.get("rule_count"),
                "rule_text": rule_text,
                "tpr": (r.get("development") or {}).get("tpr"),
                "fpr": (r.get("holdout") or {}).get("fpr"),
                "attempts": attempts(p.parent / "events.jsonl", r),
            }
        )
    return rows


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data, kind="application/json"):
        if kind == "application/json":
            data = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def route(self, post=False):
        origin = "http://127.0.0.1:" + str(self.server.server_port)
        if (
            self.headers.get("Host") != origin[7:]
            or self.headers.get("Sec-Fetch-Site") == "cross-site"
        ):
            return self.reply(403, {"error": "Chỉ truy cập từ máy này."})
        p = self.path
        if post:
            if self.headers.get("Origin") != origin or not secrets.compare_digest(
                self.headers.get("X-Lab-Key", ""), KEY
            ):
                # Drain a small declared body before closing. On Windows an unread
                # POST can otherwise reset the socket ahead of the 403 response.
                length = self.headers.get("Content-Length", "")
                if length.isascii() and length.isdecimal() and len(length) <= 4 and int(length) <= 4096:
                    self.connection.settimeout(1)
                    try:
                        self.rfile.read(int(length))
                    except TimeoutError:
                        pass
                return self.reply(403, {"error": "Phiên trình duyệt không hợp lệ."})
            n = int(self.headers.get("Content-Length", "0"))
            if (
                not 0 < n <= (1048576 if p == "/api/grade-sheet" else 4096)
                or self.headers.get_content_type() != "application/json"
            ):
                return self.reply(400, {"error": "Dữ liệu yêu cầu không hợp lệ."})
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict):
                raise ValueError("Yêu cầu phải là đối tượng JSON.")
            if p == "/api/grade-sheet":
                from .grading import save_sheet
                return self.reply(200, save_sheet(data))
            if p == "/api/qwen-reviews":
                from training.review_queue import save
                return self.reply(200, save(data))
            if p == "/api/source-window":
                from .source_window import lookup
                return self.reply(200, lookup(data))
            if p == "/api/grade-batch":
                from eval.review_batch import report
                runs = data.get("runs")
                if set(data) != {"runs"} or not isinstance(runs,list) or not all(isinstance(r,str) for r in runs):
                    raise ValueError("Chọn mã các lượt cần gộp.")
                return self.reply(200, report(runs))
            if p == "/api/close":
                if not getattr(self.server, "managed_lab", False):
                    return self.reply(
                        409,
                        {
                            "error": "Phiên này chỉ xem lịch sử hoặc do một tiến trình khác quản lý."
                        },
                    )
                reserve("close")
                try:
                    return self.reply(202, {"accepted": True})
                finally:
                    self.server.shutdown()
            if getattr(self.server, "history_only", False) and p in (
                "/api/register-input",
                "/api/vm-check",
                "/api/analyze",
                "/api/yara",
                "/api/question",
                "/api/claim-review",
                "/api/dotnet-supplement",
                "/api/field-review",
                "/api/train-ranker",
                "/api/verify-source-training",
                "/api/train-feedback",
                "/api/uri-review",
            ):
                return self.reply(
                    409, {"error": "Chế độ xem lịch sử. Mở Start-Web.ps1 để dùng lab."}
                )
            if p == "/api/vm-check":
                from .vm_check import verify_sample
                if set(data) != {"sample"}:
                    raise ValueError("Chỉ chọn tên mẫu trong danh mục VM.")
                reserve("vm-check")
                try:
                    vm = ToolClient(read(ROOT / CFG), token())
                    result = verify_sample(ROOT, vm, samples(), data["sample"])
                    return self.reply(200, result)
                finally:
                    with LOCK:
                        JOB.update(active=False)
            if p == "/api/register-input":
                from stealer_agent.demo_samples import bundled_registry
                from stealer_agent.vm_inputs import register
                reserve("register-input")
                try:
                    return self.reply(200, register(ROOT, data, ToolClient(read(ROOT / CFG), token()), bundled_registry(ROOT)))
                finally:
                    with LOCK:
                        JOB["active"] = False
            if p in ("/api/analyze", "/api/yara"):
                start(p.rsplit("/", 1)[1], data.get("sample"), data.get("fresh_context", False),
                      data.get("consensus_ranker", False))
                return self.reply(202, {"accepted": True})
            if p == "/api/dotnet-supplement":
                from .dotnet_supplement import generate
                reserve("dotnet-supplement")
                try:
                    return self.reply(200, generate(data.get("run"), read(ROOT / CFG), token()))
                finally:
                    with LOCK:
                        JOB.update(active=False)
            if p == "/api/field-review":
                from .field_review import review
                reserve("field-review")
                try:
                    return self.reply(200, review(data, read(ROOT / CFG), token()))
                finally:
                    with LOCK:
                        JOB.update(active=False)
            if p == "/api/uri-review":
                from .uri_review import generate
                if set(data) != {"run"}:
                    raise ValueError("Chỉ nhận mã lượt cần kiểm.")
                reserve("uri-review")
                try:
                    return self.reply(200, generate(data["run"], read(ROOT / CFG)))
                finally:
                    with LOCK:
                        JOB.update(active=False)
            if p == "/api/claim-review":
                from .claim_review import revisit
                reserve("claim-review")
                try:
                    return self.reply(200, revisit(data, read(ROOT / CFG)))
                finally:
                    with LOCK:
                        JOB.update(active=False)
            if p == "/api/question":
                from .review import answer

                reserve("question")
                try:
                    return self.reply(200, answer(data, read(ROOT / CFG), token()))
                finally:
                    with LOCK:
                        JOB.update(active=False)
            if p == "/api/label":
                from .review import label

                return self.reply(200, label(data))
            if p in ("/api/train-ranker", "/api/train-feedback", "/api/verify-source-training"):
                from .ranker_study import train_candidate, train_feedback, verify_source_training
                if data:
                    raise ValueError("Thực nghiệm dùng cấu hình đã chốt.")
                actions = {"/api/train-ranker": train_candidate, "/api/train-feedback": train_feedback,
                           "/api/verify-source-training": verify_source_training}
                reserve("train-ranker")
                try:
                    return self.reply(200, actions[p]())
                finally:
                    with LOCK:
                        JOB.update(active=False)
        else:
            if p.startswith("/api/unfinished/"):
                run = p.removeprefix("/api/unfinished/")
                progress = unfinished.summary(run)
                with LOCK:
                    progress["active_here"] = bool(JOB["active"] and JOB.get("kind") == "analyze"
                                                   and JOB.get("run") == run)
                return self.reply(200, progress)
            if p.startswith("/api/qwen-reviews/"):
                from training.review_queue import read_queue
                return self.reply(200, read_queue(p.removeprefix("/api/qwen-reviews/")))
            review_match = re.fullmatch(r"/api/review-effect/(\d{8}T\d{6}_[a-f0-9]{8})", p)
            if review_match:
                from eval.review_effect import review_effect
                return self.reply(200, review_effect(review_match.group(1)))
            ranker_match = re.fullmatch(r"/api/ranker-trials/(\d{8}T\d{6}_[a-f0-9]{8})", p)
            if ranker_match:
                from eval.ranker_trials import study
                return self.reply(200, study(ranker_match.group(1)))
            repeat_match = re.fullmatch(r"/api/repeat-series/(\d{8}T\d{6}_[a-f0-9]{8})", p)
            if repeat_match:
                from eval.consecutive_runs import series, web_result
                return self.reply(200, web_result(series(repeat_match.group(1))))
            match = re.fullmatch(r"/api/grade-sheet/(\d{8}T\d{6}_[a-f0-9]{8})/(raw|final)", p)
            if match:
                from .grading import load_sheet
                return self.reply(200, load_sheet(*match.groups()))
            if p in ("/", "/app.js", "/cohort-review.js", "/grading.js", "/guard-audit.js", "/ranker-study.js", "/qwen-reviews.js", "/source-window.js", "/credential-read.js", "/styles.css",
                     "/reference.html", "/reference-entry.js", "/reference.js", "/ember-capa.js", "/repeatability.js"):
                name = "index.html" if p == "/" else p[1:]
                mime = {
                    "index.html": "text/html",
                    "app.js": "application/javascript",
                    "cohort-review.js": "application/javascript",
                    "guard-audit.js": "application/javascript",
                    "ranker-study.js": "application/javascript",
                    "qwen-reviews.js": "application/javascript",
                    "grading.js": "application/javascript",
                    "repeatability.js": "application/javascript",
                    "reference.html":"text/html",
                    "reference-entry.js":"application/javascript",
                    "reference.js":"application/javascript",
                    "source-window.js": "application/javascript",
                    "credential-read.js": "application/javascript",
                    "ember-capa.js": "application/javascript",
                    "styles.css": "text/css",
                }[name]
                return self.reply(200, (STATIC / name).read_bytes(), mime)
            if p == "/api/init":
                return self.reply(
                    200,
                    {
                        "key": KEY,
                        "repeat_series": True,
                        "history_only": getattr(self.server, "history_only", False),
                        "managed_lab": getattr(self.server, "managed_lab", False),
                        "win10_guest": getattr(self.server, "win10_guest", False),
                        "samples": {
                            k: {"branch": v["branch"], "bytes": v["size_bytes"]}
                            for k, v in samples().items()
                        },
                        "history": history(),
                        "unfinished": unfinished.listing(),
                    },
                )
            if p == "/api/health":
                return self.reply(200, health())
            if p == "/api/job":
                with LOCK:
                    snapshot = {**JOB, "lines": list(JOB["lines"])}
                if snapshot["active"] and snapshot.get("kind") == "analyze" and snapshot.get("run"):
                    try:
                        snapshot["progress"] = live_progress(snapshot["run"], snapshot["sample"])
                    except (OSError, ValueError, KeyError, TypeError):
                        snapshot["progress"] = None
                return self.reply(200, snapshot)
            if p == "/api/yara":
                return self.reply(200, yara_history())
            if p == "/api/training":
                from .ranker_study import public_study, feedback_status
                from training.review_inventory import RECEIPT, published
                return self.reply(200, {**training_record(), "call_study":public_study(), "feedback":feedback_status(),
                                        "qwen_inventory": published() if RECEIPT.is_file() else None})
            if p == "/api/ranker-feedback":
                from .ranker_study import feedback_status
                return self.reply(200, feedback_status())
            if p == "/api/evaluation":
                from eval.argument_review import review as argument_review
                from eval.cross_format import published as cross_format
                from eval.table_access_study import METHOD_RESULT, method_result, published as table_access
                from eval.ordinal_review_study import PUBLIC as ordinal_receipt, published as ordinal_study
                from eval.catch_argument_study import PUBLIC as catch_receipt, published as catch_study
                from eval.catch_clean_controls import PUBLIC as control_receipt, published as catch_controls
                from eval.role_line_study import PUBLIC as roles_receipt, web_results as role_study
                from eval.send_site_study import OUT as send_receipt, check as send_score
                from eval.link_source_study import OUT as link_receipt, check as link_score, live_comparison
                from eval.parts_audit import PUBLIC as parts_receipt, score as score_parts, web_details
                from eval.report_series import ARGUMENT_SERIES, web_results
                from eval.verdict_trial import PUBLIC as verdict_receipt, score as score_verdict
                from eval.web_report_quality import current_batch, dotnet_profiles, reports
                from eval.model_identity import published as identity_pairs
                from eval.dispatch_origins import PUBLIC as dispatch_file, score as dispatch_score
                from eval.static_trace_audit import PUBLIC as trace_file, verify as verify_trace, archive_comparison
                from eval.archive_order_study import PUBLIC as order_file, score as score_order
                from eval.ember_capa_study import PUBLIC as ember_file, MERGED_PUBLIC as merged_file, score as score_ember
                from eval.vm_input_runs import PUBLIC as intake_file, score as score_inputs
                from eval.aspnet_claims import PUBLIC as aspnet_file, verify as verify_aspnet
                from eval.consecutive_runs import read_examples
                from eval.demo_review import OUT as demo_file, published as demo_review
                from eval.named_reader_study import PUBLIC as named_file, published as named_result
                from eval.gomorrah_scope import PUBLIC as scope_file, published as scope_result
                from eval.web_integration import dashboard_batches
                from eval.operation_window import (
                    PUBLIC as window_receipt, ARCHIVE_PUBLIC, FIELD_PUBLIC, check_public, field_results,
                )
                from eval.archive_operations import dashboard as archive_dashboard
                from eval.archive_technique import PUBLIC as technique_file, dashboard as technique_dashboard
                from eval.web_v5_review import FIELD_REVIEW, REVIEW, WRITER_REVIEW, checked_review, reference_breakdown
                from eval.qualifier_audit import OUT as qualifier_file, audit as qualifier_audit
                from stealer_agent.claim_qualifiers import NOTES as qualifier_notes
                from eval.injection_suite_eval import published_studies
                from eval.credential_read_study import comparison as read_comparison
                from eval.source_program_study import PUBLIC as program_file, verify as verify_programs
                from eval.credential_verdict_replay import PUBLIC as replay_file, verify as verify_replay
                from eval.search_report_pair import PAIR, compare as compare_search_reports
                from eval.omission_citations import OUT as citation_file, PUBLIC as search_study, summarize as omission_citations
                from eval.section_coverage import web_results as source_sections
                from eval.reader_origin_appendix import OUT as reader_appendix, TRIAL as reader_trial, score as reader_score
                from eval.component_study import OUT as component_receipt, web_results as component_results
                from eval.guard_claims import OUT as guard_claim_receipt

                integration_batches = dashboard_batches()
                field_review = checked_review(field=True) if FIELD_REVIEW.is_file() else None
                if field_review:
                    field_review["final_by_kind"] = reference_breakdown(field_review)
                    if qualifier_file.is_file():
                        cohorts = qualifier_audit()["cohorts"]
                        field_review["detail_audit"] = {
                            "notes": qualifier_notes,
                            "removed": cohorts[FIELD_REVIEW.name]["removed"],
                            "comparisons": [
                                {"label": label, "before": cohorts[path.name]["before"],
                                 "after": cohorts[path.name]["after"]}
                                for label, path in (("14/12", REVIEW), ("20/12 · Ghi tệp", WRITER_REVIEW),
                                                    ("20/12 · Lời gọi", FIELD_REVIEW))
                            ],
                        }
                    if technique_file.is_file():
                        field_review["archive_technique"] = technique_dashboard(read(technique_file))
                    if ARCHIVE_PUBLIC.is_file():
                        archive = check_public(read(ARCHIVE_PUBLIC), archive=True)
                        field_review["archive_comparison"] = archive_dashboard(archive)
                writer_review = checked_review(writer=True) if WRITER_REVIEW.is_file() else None
                if writer_review:
                    writer_review["final_by_kind"] = reference_breakdown(writer_review)
                    if FIELD_PUBLIC.is_file():
                        writer_review["field_comparison"] = field_results()
                base = ROOT / "deliverables/real-demo-evidence"
                guard_studies = published_studies()
                order = read(order_file) if order_file.is_file() else None
                read_study = read_comparison()
                read_study["replay"] = verify_replay(read(replay_file), read_study["explicit"])
                parts = read(parts_receipt)
                rubric = read(base / "coverage-v11-rubric.json")
                paired = read(base / "web-comparison.json")
                dispatch_rows = read(dispatch_file) if dispatch_file.is_file() else []
                repeats = base / "web-stability-python.json"
                staging = read(base / "staging-path-python.json")
                path_trials = []
                for run in [r["run"] for r in staging["runs"]] + [staging["repeat_run"]]:
                    grade = read(base / f"transfer-live-{run}.json")["graded_score"]
                    live = read(base / f"web-{run}.json")
                    edge = next(e for e in live["terminal_edges"] if e["id"] == "write-archive")
                    path_trials.append({
                        "run": run, "verified": bool(edge.get("path_check")), "score": grade,
                        "tools": live["metrics"]["tool_calls"], "seconds": live["metrics"]["elapsed_s"],
                    })
                return self.reply(
                    200,
                    {
                        "demo_review": demo_review() if demo_file.is_file() else None,
                        "rubric": {
                            k: rubric[k]
                            for k in (
                                "raw",
                                "after_filter",
                                "total_attempts",
                                "correct_verdicts",
                            )
                        },
                        "search": [
                            {
                                "sample": row["sample"],
                                "mode": row["mode"],
                                "found": len(row["covered"]),
                                "missed": len(row["missed"]),
                                "wrong": row["wrong_producer_at_graded_site"],
                                "ungraded": row["ungraded_other_sites"],
                                "precision": row["site_precision"],
                                "recall": row["site_recall"],
                                "tool_calls": row["tool_calls"],
                                "model_calls": row["model_calls"],
                                "seconds": row["elapsed_s"],
                            }
                            for row in paired["results"]
                        ],
                        "model_identity_pairs": identity_pairs(),
                        "named_reader": named_result() if named_file.is_file() else None,
                        "scope_study": scope_result() if scope_file.is_file() else None,
                        "web_integration": next((b for b in integration_batches if b["id"] == "integration-v1"), None),
                        "integration_batches": integration_batches,
                        "operation_window": check_public(read(window_receipt)) if window_receipt.is_file() else None,
                        "component_review": checked_review() if REVIEW.is_file() else None,
                        "writer_review": writer_review,
                        "field_review": field_review,
                        "guard_study": guard_studies[-1] if guard_studies else None,
                        "guard_studies": guard_studies,
                        "credential_read": read_study,
                        "source_programs": verify_programs(read(program_file)) if program_file.is_file() else None,
                        "archive_order": {**order, "scores": score_order(order)} if order else None,
                        "ember_capa": score_ember(read(ember_file)) if ember_file.is_file() else None,
                        "vm_inputs": score_inputs(read(intake_file)) if intake_file.is_file() else None,
                        "aspnet_claims": verify_aspnet(read(aspnet_file)) if aspnet_file.is_file() else None,
                        "repeat_series": read_examples(),
                        "ember_capa_merged": score_ember(read(merged_file)) if merged_file.is_file() else None,
                        "static_trace": [{**row, "external_archive": archive_comparison(row)}
                                         for row in verify_trace(read(trace_file))] if trace_file.is_file() else [],
                        "dispatch_origins": [{**summary,"sample_sha256":row["sample_sha256"],
                                              "verdict":row["verdict"],"steps":row["steps"]}
                                             for summary,row in zip(dispatch_score(dispatch_rows),dispatch_rows,strict=True)]
                                            if dispatch_rows else [],
                        "component_study": component_results() if component_receipt.is_file() else None,
                        "guard_claims": read(guard_claim_receipt) if guard_claim_receipt.is_file() else None,
                        "stability": read(repeats) if repeats.exists() else None,
                        "current_stability": web_results(),
                        "argument_stability": web_results(ARGUMENT_SERIES),
                        "argument_batch": cross_format(),
                        "reader_comparison": table_access(),
                        "ordinal_review": ordinal_study() if ordinal_receipt.is_file() else None,
                        "catch_study": catch_study() if catch_receipt.is_file() else None,
                        "catch_controls": catch_controls()["controls"] if control_receipt.is_file() else [],
                        "role_line_study": role_study() if roles_receipt.is_file() else [],
                        "intact_methods": method_result() if METHOD_RESULT.is_file() else None,
                        "verdict_format_trial": score_verdict(read(verdict_receipt)),
                        "argument_review": argument_review(),
                        "split_scores": score_parts(parts),
                        "split_details": web_details(parts),
                        "split_a09": parts["a09_source"],
                        "web_report_quality": reports(),
                        "dotnet_quality": {key: reports(sample=key) for key in dotnet_profiles()},
                        "current_batch": current_batch(),
                        "search_diversity": read(base / "search-diversity.json")["results"]
                        if (base / "search-diversity.json").is_file() else {},
                        "search_reports": compare_search_reports(read(PAIR)) if PAIR.is_file() else [],
                        "reader_origin": reader_score(read(reader_appendix), read(reader_trial)) if reader_appendix.is_file() else {},
                        "uri_study": read(base / "uri-review-study.json"),
                        "source_sections": source_sections(),
                        "omission_citations": omission_citations(read(search_study), read(citation_file))
                        if citation_file.is_file() else {},
                        "transfer_comparison": read(base / "transfer-report-comparison.json")["scores"],
                        "staging_trials": path_trials,
                        "send_site_retrieval": send_score(read(send_receipt)),
                        "link_source_study": link_score(read(link_receipt)),
                        "link_live_comparison": live_comparison(),
                        "card_supplements": read(base / "web-card-supplements.json"),
                        "cng_trial": read(base / "web-cng-review.json"),
                        "narrow_trials": read(base / "web-narrow-review.json"),
                        "dotnet_followup": read(base / "web-dotnet-followup.json")["samples"],
                        "followup_reports": read(base / "web-dotnet-followup-reports.json"),
                    },
                )
            if p == "/api/yara/regression":
                from .yara_view import regression

                return self.reply(200, regression(ROOT))
            if p.startswith("/api/model-identity/"):
                from eval.model_identity import audit

                return self.reply(200, audit(p.removeprefix("/api/model-identity/"), include_choices=True))
            if p.startswith("/api/case/"):
                return self.reply(200, case(p[len("/api/case/") :]))
        self.reply(404, {"error": "Không tìm thấy."})

    def handle_method(self, post):
        try:
            self.route(post)
        except (ConnectionAbortedError, BrokenPipeError, ConnectionResetError):
            pass
        except sqlite3.Error:
            self.reply(503, {"error":"Chưa truy cập được kho phiếu chấm trên máy. Giữ cửa sổ này và thử lại."})
        except (ValueError, OSError, RuntimeError, KeyError, TypeError) as e:
            self.reply(
                400,
                {
                    "error": str(e)[:220]
                    if type(e) is ValueError
                    else "Không đọc được bằng chứng hoặc dịch vụ lab. Kiểm tra VM, model và lượt chạy."
                },
            )

    def do_GET(self):
        self.handle_method(False)

    def do_POST(self):
        self.handle_method(True)


def check_win10():
    from scripts.win10_lab import source_id
    from scripts.check_model_store import inspect
    cfg = read(ROOT / CFG)
    vm = ToolClient({**cfg, "timeout_s": 15}, token()).inspect()
    if vm["lab_id"] != source_id(ROOT):
        raise ValueError("Win10 VM source differs. Rebuild and remount the private CD.")
    needed = {"identify", "python_ast", "test_yara", "detect_it_easy", "floss", "decompile_dotnet",
              "unpack_pyinstaller", "decompile_python", "disassemble_python"}
    missing = sorted(name for name in needed if not vm["tools"].get(name, {}).get("available"))
    if missing:
        raise ValueError("Missing VM tools: " + ", ".join(missing))
    model = OllamaClient(cfg).inspect()
    store = inspect(ROOT / "private/ollama-models", cfg["model"])
    if model["digest"] not in store["matching_manifest_digests"]:
        raise ValueError("Model differs from the project store.")
    print("Ready: Win10 VM, matching source, local", model["tag"], flush=True)


def main():
    global TOKEN_FILE
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=4180)
    p.add_argument("--history-only", action="store_true")
    p.add_argument("--win10", action="store_true")
    p.add_argument("--open-browser", action="store_true")
    p.add_argument(
        "--managed-lab",
        action="store_true",
        help="Launcher will stop its lab after normal server exit",
    )
    args = p.parse_args()
    if args.win10:
        if args.history_only:
            p.error("Choose Win10 or history only")
        TOKEN_FILE = "private/win10/lab.token"
        check_win10()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    server.history_only = args.history_only
    server.managed_lab = args.managed_lab and not args.history_only
    server.win10_guest = args.win10
    print(f"StealerLab · http://127.0.0.1:{server.server_port}", flush=True)
    try:
        if args.open_browser:
            import webbrowser
            page = "#demo-review" if args.history_only else "#new"
            webbrowser.open(f"http://127.0.0.1:{server.server_port}/{page}")
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
