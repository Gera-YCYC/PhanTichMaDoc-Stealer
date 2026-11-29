import copy
from hashlib import sha256

import pytest

from eval.section_coverage import OUT, read, summarize
from lab_web.source_window import displayed, inspect_requests, lookup
from stealer_agent.journal import canonical


@pytest.mark.parametrize("field", ["in_one_request", "extra", "user_bytes", "missing_lines", "input_sha256"])
def test_cannot_improve_coverage_by_editing_the_receipt(field):
    data = read(OUT)
    sample = data["mercurial"]
    arm = sample["arms"]["observed_anchors"]
    changed = next(s for s in arm["slots"] if s["extra"])
    if field == "in_one_request":
        arm[field].append("native-decrypt")
    elif field == "extra":
        changed[field][1] = changed[field][0]+9
    elif field == "missing_lines":
        sample[field]["native-decrypt"] = [385]
    elif field == "input_sha256":
        next(s for s in arm["slots"] if not s["extra"])[field] = "0"*64
    else:
        changed[field] = 10**9
    with pytest.raises(ValueError):
        summarize(data)


def test_a_missing_or_unreadable_request_cannot_prove_absence():
    rows = {2:"code"}
    messages = [{"content":'{"code":"2 | code"}'}]
    event = {"event":"model_request", "phase":"card_generate", "step":1, "sequence":3,
             "messages":messages, "messages_sha256":sha256(canonical(messages)).hexdigest(),
             "evidence":[{"evidence_id":"e", "lines":[{"line":2,"text":"code"}]}]}
    unknown = copy.deepcopy(event)
    unknown["messages"][0]["content"] = "{}"
    result = inspect_requests([unknown], "e", rows, {2})
    assert result["unsupported"] == [3]
    assert result["rows"][0]["in_authoring"] is None
    empty = inspect_requests([], "e", rows, {2})
    assert empty["rows"][0]["in_authoring"] is None
    unpaired = inspect_requests([event], "e", rows, {2})
    assert unpaired["rows"][0]["in_authoring"] is True
    assert unpaired["requests"][0]["response_sequence"] is None
    wrong_source = inspect_requests([event], "different", rows, {2})
    assert wrong_source["rows"][0]["in_authoring"] is False
    unknown = {**event, "evidence":[]}
    assert inspect_requests([unknown], "e", rows, {2})["unsupported"] == [3]


def test_lookup_rejects_invalid_coordinates_before_opening_a_run():
    for start,end in [(0,1),(1,13),(True,1),(2,1)]:
        with pytest.raises(ValueError, match="12 dòng"):
            lookup({"run":"unused","eid":"e","start":start,"end":end})
    assert "example.invalid" not in displayed("URL https://example.invalid")
