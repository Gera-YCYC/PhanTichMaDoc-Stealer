from copy import deepcopy

from eval.consecutive_runs import PUBLIC, compare, read, read_examples


def test_consecutive_attempts_keep_intervening_control_and_unfinished_report():
    examples = read_examples()
    cross = examples["20261128T001144_4a8326ca"]
    assert cross["attempts"][1]["run"] == "20261128T002140_6b8034a7"
    assert cross["score"] is None and cross["correct_verdicts"] is None
    stopped = examples["20261128T085636_4eaac445"]
    assert stopped["attempts"][2]["status"] == "incomplete" and stopped["score"] is None


def test_real_claim_overlap_is_distinct_from_citation_and_verdict_agreement():
    series = read_examples()["20261128T073934_730537f9"]
    score = series["score"]
    assert score["claims"]["common"] == 28 and score["claims"]["union"] == 40
    assert score["raw_spans"]["common"] == 52 and score["raw_spans"]["union"] == 57
    assert score["output_spans"]["common"] == 0 and score["output_spans"]["union"] == 161
    assert score["stable_claim_evidence"]["shared"] == 28
    assert score["quote_matches"] == {"raw": 291, "model_view": 16}
    assert score["verdict_agreement"] and series["correct_verdicts"] == 0


def test_same_words_cannot_substitute_for_shared_evidence_or_missing_rows():
    rows = deepcopy(read(PUBLIC)["20261129T061320_259e32c5"]["attempts"])
    target = next(c for c in rows[0]["claims"] if all(
        any(other["key"] == c["key"] for other in r["claims"]) for r in rows[1:]))
    target["spans"][0]["raw_span"] = "f" * 64
    assert compare(rows)["score"]["stable_claim_evidence"]["different"] == 1
    target["spans"][0]["raw_span"] = None
    score = compare(rows)["score"]
    assert score["raw_spans"] is None and score["stable_claim_evidence"]["unavailable"] == 1
