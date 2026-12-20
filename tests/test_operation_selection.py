"""Regression tests for the bounded VM context and the protected review slots."""

from copy import deepcopy

import pytest

from stealer_agent import flow_review
from vm_tools.operation_selection import archive_operations, select_operations


def select(sites, *, anchors=(2, 3, 4, 5), linked=(), visible=(), long_line=None):
    lines = [{"line": i, "text": "x" * 4000 if i == long_line else f"row{i}"} for i in range(1, 20)]
    facts = [{"fact_id": str(n), "ranges": [{"line": i, "end_line": i} for i in (dep, n)]}
             for dep, n in sites]
    context = {"lines": [lines[n - 1] for n in linked]}
    chosen, rows = select_operations({"lines": lines}, facts, anchors, set(visible) | set(anchors), context)
    return [int(f["fact_id"]) for f in chosen], set(rows)


def test_extra_slots_reuse_rows_without_expanding_evidence():
    sites = [(1, n) for n in range(2, 12)]
    kept, rows = select(sites + sites, anchors=(2, 2, 3, 4, 5), visible=(6, 7, 8), linked=(9, 10))
    assert kept == list(range(2, 10))
    assert rows == set(range(1, 10))
    # A nearby visible call needs a new import. A hidden call shares an import.
    kept, rows = select(sites[:4] + [(16, 6), (1, 7), (1, 8)], visible=(6, 8))
    assert kept == [2, 3, 4, 5, 8]
    assert 6 not in rows and 7 not in rows and 16 not in rows


def test_priority_and_row_budget_apply_to_primary_and_supplemental_slots():
    sites = [(1, n) for n in range(2, 9)]
    kept, rows = select(sites, anchors=(6,), visible=(2, 3, 4, 5, 7, 8), long_line=3)
    assert kept == [6, 5, 7, 4, 8, 2]
    assert 3 not in rows
    assert select(sites, long_line=1) == ([], set())


def test_archive_calls_use_only_present_rows_from_the_verified_part(tmp_path):
    from test_archive_link import SOURCE
    from vm_tools.archive_link import find_witness
    from vm_tools.evidence import EvidenceStore
    from vm_tools.operation_facts import extract_operations

    source = SOURCE.replace("    with open", "    msg.attach(note)\n    with open")
    store = EvidenceStore(tmp_path)
    page = store.add(sample="draft.txt", sample_sha256="a" * 64,
                     tool="decompile_python", backend="test", text=source)
    record = store.get(page["evidence_id"], page["sample_sha256"])
    facts = extract_operations(record)["facts"]
    first, second = [f for f in facts if f["operation"] == "mime_attach"]
    serialize, = [f for f in facts if f["operation"] == "mime_serialize"]
    present = {row["line"] for row in record["lines"]}
    witness = find_witness(record, facts, present)

    def additional(selected, rows=present):
        return archive_operations(record, facts + facts, selected, rows, witness)

    assert additional([]) == [second, serialize]
    assert additional([first, second]) == [serialize]
    for binding in second["ranges"][:2]:
        assert additional([], present - {binding["line"]}) == []
    assert additional([], present - {second["ranges"][-1]["line"]}) == [serialize]
    assert additional([dict(first, fact_id=str(i)) for i in range(7)]) == [second]
    assert additional([dict(first, fact_id=str(i)) for i in range(8)]) == []
    record["lines"][second["ranges"][0]["line"] - 1]["text"] = "x" * 4000
    assert additional([]) == []


def test_archive_argument_requires_coherent_roles_and_individually_visible_spans(tmp_path):
    from test_archive_link import SOURCE, analyze

    proof = analyze(tmp_path, SOURCE)
    record = {"evidence_id": proof["evidence_id"], "line_map": dict(enumerate(SOURCE.splitlines(), 1))}
    trail = {r["role"]: {**r, "eid": proof["evidence_id"], "end": r["line"]} for r in proof["roles"]}
    refs = flow_review.archive_argument(record, trail)
    assert len(refs) == 5
    assert "chosen = bundle" in refs[1]["quote"] and "draft(chosen)" in refs[2]["quote"]
    for bad in ({"eid": "other"}, {"line": trail["caller_result"]["line"]}):
        broken = deepcopy(trail)
        broken["caller_argument"].update(bad)
        assert flow_review.archive_argument(record, broken) is None
    record["line_map"][trail["return"]["line"]] = "[REDACTED-PRIVATE-FRAGMENT]"
    assert flow_review.archive_argument(record, trail) is None
    assert flow_review.archive_argument(record, {}) is None


def test_result_context_must_cover_both_definitions_and_respect_masks():
    record = {"evidence_id": "record", "line_map": {i: f"row {i}" for i in range(1, 20)},
              "context_links": [{"call_line": n, "callee_complete": True,
                                 "ranges": [{}, {"line": n-4, "end_line": n-1}]} for n in (5, 9)]}
    processed = {"roles": {"operation": 2, "transform_return": 3, "invocation": 5,
                           "producer_return": 8, "producer_call": 9},
                 "refs": [{"line": n, "end": n} for n in (2, 3, 5, 8, 9, 12)]}
    refs = flow_review.result_references(record, processed)
    assert [(r["line"], r["end_line"]) for r in refs] == [(1, 3), (5, 8), (9, 9), (12, 12)]
    record["line_map"][6] = "[UNKNOWN]"
    assert len(flow_review.result_references(record, processed)) == 6
    del record["line_map"][2]
    assert flow_review.result_references(record, processed) is None


def test_reserved_flow_slot_survives_relative_uri_review(monkeypatch):
    from stealer_agent import uri_evidence

    monkeypatch.setattr(uri_evidence, "sites", lambda *_: [{"value": "example"}])
    claims = [{"id": f"C{i + 1}"} for i in range(49)]
    assert uri_evidence.review({}, "a" * 64, None, None, claims, [], reserved=1) == []
    assert len(claims) == 49


def test_operation_receipt_binds_the_reference_rows_and_original_requests():
    from eval.operation_window import PUBLIC, check_public, read

    receipt = check_public(read(PUBLIC))
    assert sum(r["searches"] for r in receipt["cases"].values()) == 27
    assert sum(len(r["added"]) for r in receipt["cases"].values()) == 10
    assert sum(not gap["before"] and gap["after"] for r in receipt["cases"].values()
               for gap in r["covered_gaps"]) == 6
    changed = deepcopy(receipt)
    changed["cases"]["python"]["covered_gaps"][0]["lines"].pop()
    with pytest.raises(ValueError, match="Different reference rows"):
        check_public(changed)
    changed = deepcopy(receipt)
    changed["cases"]["python"]["per_search"][0] = [2, 8]
    with pytest.raises(ValueError, match="Invalid expansion"):
        check_public(changed)


def test_extra_field_use_respects_primary_slots_and_visible_rows():
    rows = [{"line": i, "text": "sample"} for i in range(1, 10)]
    facts = [{"fact_id": str(n), "ranges": [{"line": n, "end_line": n}]} for n in range(1, 9)]
    extra = {"operation": "field_call_argument", "fact_id": "link",
             "ranges": [{"line": 9, "end_line": 9}, {"line": 1, "end_line": 1}]}

    def chosen(original, visible):
        result, _ = select_operations({"lines": rows}, [extra, *original], [1], visible, {"lines": []})
        return result

    assert chosen(facts, set(range(1, 10))) == facts
    assert chosen(facts[:2], {1, 2}) == facts[:2]
    assert chosen(facts[:2], {1, 2, 9}) == [*facts[:2], extra]


def test_field_experiment_keeps_the_two_dropped_claims_separate_from_the_final_score():
    from eval.operation_window import FIELD_PUBLIC, check_field_comparison, field_results, read
    from eval.web_v5_review import checked_review

    measured = field_results()
    assert (measured["before"], measured["after"], measured["searches"]) == (49, 51, 27)
    assert [s["claim"] for s in measured["sites"] if s["selected"]] == ["C6", "C8"]
    review = checked_review(writer=True)
    assert review["scores"]["final"]["atomic"]["correct"] == 44
    assert {s["unit"] for s in measured["sites"]} == set(review["cases"]["gomorrah"]["gaps"]["lost_at_review"])

    receipt = read(FIELD_PUBLIC)
    receipt["earlier_reviews"].pop()
    with pytest.raises(ValueError, match="Missing earlier attempts"):
        check_field_comparison(receipt)
    receipt = read(FIELD_PUBLIC)
    receipt["field_proofs"]["lines"][0][0] += 1
    with pytest.raises(ValueError, match="argument sites|original claim citations"):
        check_field_comparison(receipt)
    receipt = read(FIELD_PUBLIC)
    row = receipt["cases"]["gomorrah"]
    next(f for f in row["added"] if f["operation"] == "field_call_argument")["selected"] = False
    with pytest.raises(ValueError, match="Argument vote"):
        check_field_comparison(receipt)


def test_archive_comparison_checks_original_lines_and_does_not_upgrade_the_verdict():
    from eval.archive_operations import dashboard
    from eval.operation_window import ARCHIVE_PUBLIC, check_public, read

    receipt = check_public(read(ARCHIVE_PUBLIC), archive=True)
    summary = dashboard(receipt)
    assert (summary["before"], summary["after"], summary["searches"]) == (21, 23, 12)
    assert summary["message_send"] == "supported" and summary["write_archive"] == "partial"
    assert all(v["selected"] for v in summary["sites"])
    assert [(v["route"], v["selected"]) for v in summary["flows"]] == [
        ("attachment_payload", True), ("attachment_to_send", True)
    ]
    changed = deepcopy(receipt)
    changed["archive_check"]["sites"][0]["lines"][-1] = [94, 94]
    with pytest.raises(ValueError, match="Different MIME source"):
        check_public(changed, archive=True)
    changed = deepcopy(receipt)
    changed["archive_check"]["after"]["complete_paths"] = 1
    with pytest.raises(ValueError, match="Unsupported complete path"):
        check_public(changed, archive=True)
    changed = deepcopy(receipt)
    changed["cases"]["python"]["covered_gaps"].pop()
    with pytest.raises(ValueError, match="MIME coverage"):
        check_public(changed, archive=True)


def test_archive_comparison_rejects_a_different_attachment_or_missing_row():
    from eval.operation_window import check_archive_extension

    before = {"lines": [{"line": i} for i in (1, 2, 4, 5)],
              "archive_link": {"roles": [{"role": "attach", "line": 4}, {"role": "serialize", "line": 5}]}}
    fact = {"operation": "mime_attach", "ranges": [{"line": 1, "end_line": 2}, {"line": 4, "end_line": 4}]}
    after = {**before, "operation_facts": [fact]}
    check_archive_extension(before, after)
    for index, start, end in ((-1, 2, 2), (0, 1, 3)):
        changed = deepcopy(after)
        changed["operation_facts"][0]["ranges"][index].update(line=start, end_line=end)
        with pytest.raises(ValueError, match="Unbound MIME call"):
            check_archive_extension(before, changed)
