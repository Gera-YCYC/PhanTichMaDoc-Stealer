"""Read-only progress from local investigation journals that lack a web report."""
from collections import Counter
from datetime import datetime, timezone

from stealer_agent.contracts import TOOLS
from stealer_agent.journal import verified_entries
from . import cases


EVENTS = {
    "run_started": "Mở lượt",
    "preflight": "Kiểm tra môi trường",
    "action_dispatched": "Gọi công cụ",
    "observation": "Nhận kết quả công cụ",
    "model_request": "Ghi yêu cầu cho mô hình",
    "model_response": "Nhận phản hồi mô hình",
    "card_claim_proposed": "Đề xuất nhận định",
    "card_claim_review": "Ghi kết quả duyệt",
    "run_error": "Ghi nhận lỗi",
    "run_finished": "Đã ghi sự kiện kết thúc",
}
PHASES = {"react": "ReAct", "card_review": "Duyệt nhận định",
          "card_generate": "Soạn nhận định", "card_verdict": "Xét kết luận"}
INVALID = (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError)


def journal_path(run):
    folder = cases.directory(run)
    path = folder / "events.jsonl"
    if folder.name != run or path.is_symlink() or not path.is_file():
        raise ValueError("Đường dẫn nhật ký không hợp lệ.")
    return path


def snapshot(path):
    """Check only complete records from one read, even if the writer is still active."""
    data, separator, tail = path.read_bytes().rpartition(b"\n")
    lines = data.split(b"\n") if separator else []
    return verified_entries(lines), bool(tail)


def sample_for(first, registry):
    sample = first["sample"]
    expected = registry[sample]["sha256"]
    if first["event"] != "run_started" or first["config"]["expected_sample_sha256"] != expected:
        raise ValueError("Nhật ký khác tệp đã đăng ký.")
    return sample


def listing():
    """Check just the header here. Open and recheck the full chain on selection."""
    registry = cases.samples()
    items = []
    for path in sorted((cases.ROOT / "runs").glob("*/events.jsonl"), reverse=True):
        run = path.parent.name
        if not cases.RUN.fullmatch(run) or path.with_name("report.redacted.json").exists():
            continue
        try:
            with journal_path(run).open("rb") as stream:
                first = next(verified_entries([stream.readline()]))
                sample = sample_for(first, registry)
        except INVALID:
            sample = None
        items.append({"run": run, "sample": sample})
    return items


def summary(run):
    try:
        path = journal_path(run)
        if path.with_name("report.redacted.json").is_file():
            cases.trusted_report(run)
            return {"run": run, "has_report": True}
        entries, partial = snapshot(path)
        first = next(entries, None)
        if not first:
            raise ValueError("Thiếu sự kiện mở lượt.")
        registry = cases.samples()
        sample = sample_for(first, registry)
        return summarize(run, sample, registry[sample]["sha256"], first, entries, partial)
    except INVALID:
        # Log parser exceptions may include private fields or contents.
        raise ValueError("Chưa xác minh được nhật ký, mã lượt hoặc tệp đầu vào. Hãy kiểm tra lại.") from None


def summarize(run, sample, expected, first, entries, partial):
    counts = Counter()
    calls = {}
    bound = False
    last = first
    for event in entries:
        kind = event["event"]
        if kind == "run_started" or last["event"] == "run_finished":
            raise ValueError("Sai ranh giới lượt.")
        counts[kind] += 1
        last = event
        if kind == "sample_binding":
            if (bound or event["run"] != run or event["sample"] != sample
                    or event["expected_sha256"] != expected):
                raise ValueError("Sai liên kết lượt.")
            bound = True
        elif kind == "action_dispatched":
            step, action = event["step"], event["action"]
            if type(step) is not int or step <= 0 or step in calls or action not in TOOLS:
                raise ValueError("Lần gọi không hợp lệ.")
            calls[step] = {"step": step, "tool": action, "status": None}
        elif kind == "observation":
            raw = event["raw"]
            call = calls[event["step"]]
            if (raw["sample"] != sample or raw["sample_sha256"] != expected or call["status"] is not None
                    or event.get("action", call["tool"]) != call["tool"]):
                raise ValueError("Kết quả khác lần gọi.")
            call["status"] = "ok" if raw["status"] == "ok" else "error"
        elif kind == "run_finished":
            result = event["result"]
            if (result["run_id"] != run or result["sample"] != sample
                    or result["sample_sha256"] not in (expected, None)):
                raise ValueError("Kết quả khác lượt.")
    if not bound:
        # Early versions predate sample_binding. Expose that limitation to the reader.
        started = datetime.fromisoformat(first["timestamp"]).astimezone(timezone.utc)
        if first["config"].get("neutral_sample_id") or started.strftime("%Y%m%dT%H%M%S") != run[:15]:
            raise ValueError("Thiếu liên kết lượt.")
    step = last.get("step")
    return {
        "run": run, "sample": sample, "has_report": False, "bound": bound, "partial": partial,
        "events": last["sequence"], "last_at": datetime.fromisoformat(last["timestamp"]).isoformat(),
        "event": EVENTS.get(last["event"], "Sự kiện khác"), "phase": PHASES.get(last.get("phase")),
        "step": step if type(step) is int and step > 0 else None,
        "requests": counts["model_request"], "responses": counts["model_response"],
        "proposed": counts["card_claim_proposed"], "reviewed": counts["card_claim_review"],
        "calls": list(calls.values()),
    }
