"""Guard against counting retrieved lines as report improvements or hiding .NET losses."""
from copy import deepcopy

import pytest

from eval.ranker_vm_study import OUTPUT, audit, coverage, merge_results, read
from eval.web_v5_review import FIELD_REVIEW


def test_vm_receipt_preserves_regressions():
    results = audit()["summary"]
    assert sum(case["searches"] for case in results.values()) == 38
    assert "total" not in results["aspnet"]
    assert results["python"]["candidate"]["found"] == 35
    assert results["gomorrah"]["deployed"]["found"] == 32
    assert results["gomorrah"]["candidate"]["found"] == 31
    assert len(results["gomorrah"]["lost_previously_reported"]) == 2


def test_vm_replay_requires_original_observations():
    cases = read(OUTPUT)["cases"]
    returned = {key: deepcopy(case["searches"]) for key, case in cases.items()}
    returned["python"][0]["deployed"]["rows_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="original query"):
        merge_results(cases, returned)


def test_partial_or_out_of_bounds_vm_results_fail():
    case = read(OUTPUT)["cases"]["python"]
    review = read(FIELD_REVIEW)
    last = case["searches"].pop()
    with pytest.raises(ValueError, match="Missing searches"):
        coverage("python", case, review)
    case["searches"].append(last)
    last["candidate"]["ranges"] = [[1, case["total_lines"] + 1]]
    with pytest.raises(ValueError, match="outside source"):
        coverage("python", case, review)
