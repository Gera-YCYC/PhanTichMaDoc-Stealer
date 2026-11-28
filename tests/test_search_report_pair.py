import pytest

from eval.search_report_pair import PAIR, compare, read


def test_pair_rejects_swapped_search_modes():
    pair = read(PAIR)
    pair["runs"]["ranked"], pair["runs"]["fresh"] = pair["runs"]["fresh"], pair["runs"]["ranked"]
    with pytest.raises(ValueError, match="Configuration differs"):
        compare(pair)


def test_pair_rejects_other_model_budget():
    pair = read(PAIR)
    pair["settings"]["num_ctx"] += 1
    with pytest.raises(ValueError, match="Configuration differs"):
        compare(pair)
