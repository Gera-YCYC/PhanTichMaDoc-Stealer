import json

import pytest

from eval.release_repeat import PUBLIC, overlap, score


@pytest.mark.parametrize("field", ["run", "source", "model", "config", "neutral_id", "key", "elapsed_s"])
def test_repeat_rejects_duplicate_or_altered_real_attempt(field):
    data = json.loads(PUBLIC.read_bytes())
    first, second, _ = data["attempts"]
    if field == "run":
        second[field] = first[field]
    elif field == "neutral_id":
        second[field] = False
    elif field == "key":
        second["claims"][0]["key"][1] += "?"
    elif field == "elapsed_s":
        second["metrics"][field] += 1
    else:
        second[field] = "0" * 64
    with pytest.raises(ValueError):
        score(data)


def test_no_citations_is_unmeasurable():
    assert overlap([set(), set(), set()]) == {"common":0, "union":0, "ratio":None}
