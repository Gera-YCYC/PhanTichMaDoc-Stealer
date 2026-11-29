"""Regression tests. The portable input is the numeric projection of three real reviews."""
from copy import deepcopy

import pytest

from eval.uri_review_study import BASE, OUT, ROOT, TRIALS, read, verify
from stealer_agent.uri_evidence import pending_sites, sites, supported


def test_portable_real_trials():
    data = read(OUT)
    score = verify(data)
    assert score == {"sites":4, "values":2, "exact_reference_pairs":1, "reference_pairs":2,
                     "calls":6, "kept":0, "journals":16, "ilspy_hits":0, "other_tool_hits":0}
    assert [d["reported_lines"] for d in data["trials"][-1]["decisions"]] == [[3603,3603], [3681,3681]]
    assert all(d["role"] == "address_argument" and not d["literal_matches"] for d in data["trials"][-1]["decisions"])
    previous = data["cases"][1]
    accepted = [{"kind":"ioc","value":v} for v, ids in previous["previous_claims"].items() if ids]
    assert not list(pending_sites(previous["sites"], accepted))


def test_refuse_changed_receipt():
    data = read(OUT)
    data["trials"][1]["kept"] += 1
    with pytest.raises(ValueError, match="Inconsistent"):
        verify(data)


@pytest.mark.skipif(not (ROOT / "runs" / BASE / "events.jsonl").is_file(), reason="requires the sealed VM journal")
def test_local_source_and_request_integrity(tmp_path):
    import json
    from lab_web.cases import directory, records_for, trusted_report
    from lab_web.uri_review import check_exchange
    from stealer_agent.journal import canonical
    from stealer_agent.reporting import write_report
    from hashlib import sha256

    report = trusted_report(BASE)
    digest = report["sample_sha256"]
    records = records_for(BASE)
    found = sites(records, digest)
    assert not sites(records, "0" * 64)
    s = found[0]
    eid = s["evidence_id"]
    log = directory(BASE) / "uri-reviews" / TRIALS[-1] / "events.jsonl"
    rows = [json.loads(x) for x in log.read_bytes().splitlines()]
    req, rsp, decision = rows[1:4]
    check_exchange(req, rsp, decision, found, records, "vm_lines_api")
    assert not supported(s, rsp["action"])
    # Resealing a changed prompt hash must not make edited source into VM evidence.
    req["messages"][1]["content"] = "[]"
    req["messages_sha256"] = sha256(canonical(req["messages"])).hexdigest()
    with pytest.raises(ValueError, match="ILSpy"):
        check_exchange(req, rsp, decision, found, records, "vm_lines_api")

    for change in ("gap", "literal", "output", "swap_arguments"):
        rec = deepcopy(records[eid])
        n = s["literal_line"]
        if change == "gap":
            del rec["line_map"][n+1]
        elif change == "literal":
            rec["line_map"][n] = rec["line_map"][n].replace(s["value"], s["value"]+"123")
        elif change == "output":
            rec["output_sha256"] = "0"*64
        else:
            fact = next(f for f in rec["operation_facts"] if f["fact_id"] == s["fact_id"])
            a, b = (fact["inputs"][k] for k in ("address_expression","file_path_expression"))
            row = s["argument_line"]
            rec["line_map"][row] = rec["line_map"][row].replace(a+", "+b, b+", "+a)
            assert rec["line_map"][row] != records[eid]["line_map"][row]
        assert s not in sites({eid:rec}, digest)

    original = read(directory(BASE) / "report.private.json")
    write_report(tmp_path, {**original, "relative_uri_sites":found})
    assert read(tmp_path / "report.private.json")["analysis"] == original["analysis"]
    markdown = (tmp_path / "report.md").read_text(encoding="utf8")
    for site in found:
        assert f"| {site['literal_line']} | {site['argument_line']} |" in markdown
