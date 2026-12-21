"""Check that changes to human grading cannot be mistaken for losses during review."""
from copy import deepcopy

import pytest

from eval.review_effect import compare_sheets


def pair():
    def claim(key):
        return {"claim_key": key, "kind": "behavior", "agent_claim": key, "citations": [{"line": 1}],
                "label": "correct", "grounded": True}

    raw = {
        "revision": 1, "score": {"reference_coverage": {"covered": 2}, "metrics": {"recall": 1}},
        "form": {"stage": "raw", "run_id": "example", "sample_sha256": "a" * 64, "journal_tip": "b" * 64,
                 "verdicts": [{"predicted": "malicious"}], "claims": [claim("C1"), claim("C2")],
                 "reference_set": {"sha256": "c" * 64, "mapping": {"U1": "C1", "U2": "C2"}}},
    }
    final = deepcopy(raw)
    final["form"].update(stage="final", claims=[claim("C1")], verdicts=[{"predicted": "suspicious"}])
    final["form"]["reference_set"]["mapping"]["U2"] = "missed"
    final["score"] = {"reference_coverage": {"covered": 1}, "metrics": {"recall": 0.5}}
    return raw, final


def test_removed_claim_can_lose_a_unit_or_have_another_citation():
    raw, final = pair()
    result = compare_sheets(raw, final)
    assert result["removed"] == ["C2"]
    assert result["verdicts"] == ["malicious", "suspicious"]
    assert result["comparison"]["lost"] == {"U2": "C2"}
    assert result["comparison"]["covered"] == [2, 1]
    final["form"]["reference_set"]["mapping"]["U2"] = "C1"
    final["score"] = deepcopy(raw["score"])
    assert compare_sheets(raw, final)["comparison"]["lost"] == {}


@pytest.mark.parametrize("field", ["journal_tip", "sample_sha256", "run_id", "stage"])
def test_pair_requires_a_single_run(field):
    raw, final = pair()
    final["form"][field] = "other"
    with pytest.raises(ValueError, match="cùng một lượt"):
        compare_sheets(raw, final)


def test_changed_citation_is_not_a_retained_claim():
    raw, final = pair()
    final["form"]["claims"][0]["citations"][0]["line"] = 2
    with pytest.raises(ValueError, match="trích dẫn"):
        compare_sheets(raw, final)


def test_show_removed_ids_while_grades_or_common_reference_are_pending():
    raw, final = pair()
    raw["form"]["reference_set"]["sha256"] = "d" * 64
    assert compare_sheets(raw, final)["comparison"] is None
    final["score"] = None
    result = compare_sheets(raw, final)
    assert result["comparison"] is None and result["removed"] == ["C2"]


@pytest.mark.parametrize("change", ["label", "grounded", "lost", "gained"])
def test_inconsistent_grading_on_kept_claims_blocks_attribution(change):
    raw, final = pair()
    if change == "lost":
        final["form"]["reference_set"]["mapping"]["U1"] = "missed"
    elif change == "gained":
        raw["form"]["reference_set"]["mapping"]["U1"] = "missed"
    else:
        final["form"]["claims"][0][change] = "incorrect" if change == "label" else False
    result = compare_sheets(raw, final)
    assert result["conflicts"] == ["C1"]
    assert result["comparison"] is None
