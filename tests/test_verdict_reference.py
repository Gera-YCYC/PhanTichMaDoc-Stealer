import pytest

from eval.model_identity import compare


@pytest.mark.parametrize("digest, expected", [
    ("bcb6a8883c6066a943302d00489d3bb5a5a2419d00f5db7defea9fedadae2270", "benign"),
    ("93d03c6d0c24ce480a06e77c84b33e0bbc0d606fd055ef7cedf772db05c7891d", "malicious"),
    ("0" * 64, None),
])
def test_grading_follows_reference_digest_even_with_an_unknown_name(digest, expected):
    row = {"sample": "unlabelled.bin", "sample_sha256": digest, "model_digest": "model",
           "other_config_sha256": "config", "status": "completed_test", "verdict": "malicious",
           "report_method": "method"}
    result = compare(dict(row, run="first", neutral_id=False), dict(row, run="second", neutral_id=True))
    assert result["expected"] == expected
    assert result["strict_correct"] == [None if expected is None else expected == "malicious"] * 2
