"""Verify the public comparison even on a checkout without local case files."""
import json

import pytest

from eval.demo_review import DOTNET, FIRST, LAST, OUT, evaluate, published, read


def test_demo_reports_are_graded_individually():
    result = published()
    first, second, net = result["reports"]
    assert result["coverage"] == {"matched": 47, "total": 76, "recall": 47 / 76, "needed": 7}
    assert [r["final"]["total"] for r in result["reports"]] == [42, 41, 48]
    assert sum(r["raw"]["total"] for r in result["reports"]) == 139
    assert [r["final"]["atomic"]["correct"] for r in result["reports"]] == [23, 23, 24]
    for report in (first, second):
        assert report["gained"] == ["PY24-A20", "PY24-A21"]
        assert report["lost"] == ["PY24-A01"]
        assert report["flagged"] == ["C6"]
        assert report["replay"]["matched"] == report["final"]["matched"]
        assert report["replay"]["claims"]["incorrect"] == report["final"]["claims"]["incorrect"] - 1
        assert report["links"]["complete_paths"] == 0
    assert net["gained"] == ["chrome-decrypt-call", "opera-decrypt-call"]
    assert net["lost"] == [] and net["replay"] == net["final"]
    assert all(r["verdict"] == "suspicious" and r["expected"] == "malicious" for r in result["reports"])
    text = json.dumps(read(OUT))
    for key in ("quote", "text", "prompt", "value", "path", "command", "line_map"):
        assert f'"{key}":' not in text


def test_overlapping_windows_include_interruptions_and_source_change():
    result = published()
    windows = result["windows"]
    assert len(windows) == 7
    assert result["stability"] is None and result["incomplete"] == LAST
    assert windows[-1]["runs"][0] == FIRST and windows[-1]["score"] is None
    assert [(w["score"]["common"], w["score"]["union"]) for w in windows if w["score"]] == [
        (33, 56), (39, 52), (33, 58), (31, 57)]
    assert all(a["runs"][1:] == b["runs"][:2] for a, b in zip(windows, windows[1:]))


@pytest.mark.parametrize("field", ["grade", "interruption", "filter", "source", "timeline", "context"])
def test_rejects_mismatched_demo_evidence(field):
    data = read(OUT)
    if field == "grade":
        data["cases"][FIRST]["claims"][5].update(label="correct", errors=[])
    elif field == "interruption":
        data["attempts"][-1]["verdict"] = "benign"
    elif field == "filter":
        data["attempts"][0]["flagged"] = ["C99"]
    elif field == "source":
        data["dotnet"]["source"] = "0" * 64
    elif field == "timeline":
        data["timeline"].pop(1)
    else:
        data["cases"][DOTNET]["claims"][43]["signature"] = "1" * 64
    with pytest.raises(ValueError):
        evaluate(data)
