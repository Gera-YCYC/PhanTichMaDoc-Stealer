"""Static controls for the archive input path. These snippets are never executed."""

from copy import deepcopy

import pytest

from stealer_agent.investigation import ledger
from stealer_agent.staging_evidence import checked_path
from stealer_agent.writer_destinations import compare_calls
from lab_web.cases import writer_destination_review
from lab_web.cases import archive_cleanup_review
from vm_tools.evidence import EvidenceStore
from vm_tools.operation_facts import extract_operations
from vm_tools.staging_link import find_witness


DOCUMENTS = """import shutil
base = "project"
groups = {"north": 1, "south": 2}
def labels():
    names = []
    for key, value in groups.items():
        if value:
            names.append(key)
    return names
def note():
    return "agenda"
def store(group, title, content):
    with open(base + f"/reports/{group}/{title}.txt", "w") as stream:
        stream.write(content)
def bundle():
    shutil.make_archive(base + "/output", "zip", base + "/reports")
def prepare():
    selected = labels()
    for group in selected:
        text = note()
        store(group, "meeting", text)
    finished = bundle()
"""


def inspect(tmp_path, code=DOCUMENTS, visible=None):
    store = EvidenceStore(tmp_path)
    page = store.add(
        sample="agenda.py",
        sample_sha256="c" * 64,
        tool="decompile_python",
        backend="test",
        text=code,
    )
    rec = store.get(page["evidence_id"], page["sample_sha256"])
    facts = extract_operations(rec)["facts"]
    lines = {r["line"]: r["text"] for r in rec["lines"]}
    witness = find_witness(rec, facts, set(lines) if visible is None else visible)
    return {**rec, "line_map": lines, "operation_facts": facts, "staging_link": witness}


def test_proves_lexical_child_while_archive_membership_remains_open(tmp_path):
    rec = inspect(tmp_path)
    path = checked_path(rec, rec["sample_sha256"])
    assert path["component_count"] == 2
    assert path["roles"]["write"] == 14
    graph = ledger({rec["evidence_id"]: rec}, rec["sample_sha256"])
    edge = next(e for e in graph["edges"] if e["id"] == "write-archive")
    assert edge["path_check"] == path
    assert edge["status"] == "partial"
    assert path["unresolved"] == "file_presence_at_archive_time"


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ('"/reports/{group}/', '"/reports-old/{group}/'),
        ('"/reports/{group}/', '"/reports/../other/{group}/'),
        ('"south": 2', '"../south": 2'),
        ('"south": 2', '"NUL": 2'),
        ('"south": 2', "external_name: 2"),
        ("groups.items():", "groups.items():\n        groups.update(other)"),
        (
            "selected = labels()",
            "selected = labels()\n    selected.append(external_name)",
        ),
        ("text = note()", "text = note()\n        group = other"),
        ("text = note()", "text = note()\n        text = other"),
        ('"meeting", text)', "external_name, text)"),
        ('"meeting", text)', '"meeting", unrelated)'),
        (
            "def store(group, title, content):",
            "def store(group, title, content):\n    title = external_name",
        ),
        ("stream.write(content)", "stream.write(other)"),
        ('f"/reports/{group}/', 'f"/reports/{group!r}/'),
        ('"zip", base + "/reports"', '"zip", another + "/reports"'),
        ("def labels():", "alias = groups\ndef labels():"),
        ("names.append(key)", "names.append(value)"),
        ("finished = bundle()", "if enabled:\n        finished = bundle()"),
        ("def note():", "def note():\n    global base"),
        (
            'shutil.make_archive(base + "/output", "zip", base + "/reports")',
            'unrelated(base + "/output", "zip", base + "/reports"); shutil.make_archive(base + "/output", "zip", base + "/other")',
        ),
    ],
)
def test_incomplete_ambiguous_or_outside_input_has_no_path_certificate(
    tmp_path, before, after
):
    assert before in DOCUMENTS
    assert inspect(tmp_path, DOCUMENTS.replace(before, after))["staging_link"] is None


def test_unrelated_search_does_not_enlarge_result(tmp_path):
    assert inspect(tmp_path, visible={1})["staging_link"] is None


def test_guarded_view_must_still_contain_all_certificate_rows(tmp_path):
    rec = inspect(tmp_path)
    assert checked_path(rec, rec["sample_sha256"])
    for change in ("removed", "masked", "different_hash", "different_sample"):
        copy = deepcopy(rec)
        first = copy["staging_link"]["lines"][0]
        if change == "removed":
            del copy["line_map"][first]
        elif change == "masked":
            copy["line_map"][first] = "[REDACTED-INJECTION]"
        elif change == "different_hash":
            copy["staging_link"]["component_count"] += 1
        else:
            copy["sample_sha256"] = "b" * 64
        assert checked_path(copy, rec["sample_sha256"]) is None


def test_compare_filename_arguments_and_keep_terminal_map_separate(tmp_path):
    line = '        store(group, "meeting", text)'
    rec = inspect(tmp_path, DOCUMENTS.replace(line, line + '\n' + line.replace("meeting", "MEETING")
                                               + '\n' + line.replace("meeting", "minutes")))
    digest = rec["sample_sha256"]
    records = {rec["evidence_id"]: rec}
    graph = ledger(records, digest)
    edge = next(x for x in graph["edges"] if x["id"] == "write-archive")
    view = writer_destination_review(records, graph, digest, terminal=True)
    check = view["check"]
    assert view["origin"] == "terminal" and edge["status"] == "partial"
    first = check["first"]
    assert check["calls"] == [{"line": first + 1, "same_basename": True}, {"line": first + 2, "same_basename": False}]
    assert check["unresolved_lines"] == []
    edge["writer_destinations"]["calls"].clear()
    with pytest.raises(ValueError, match="Kết quả so"):
        writer_destination_review(records, graph, digest, terminal=True)
    del edge["writer_destinations"]
    old_graph = deepcopy(graph)
    replay = writer_destination_review(records, graph, digest, terminal=True)
    assert replay["origin"] == "journal_replay" and replay["check"] == check
    assert graph == old_graph


@pytest.mark.parametrize("unknown", [None, 'other(group, "agenda", text)', "store(group, name, text)",
                                      "    if changed:", 'store(group, "title", (store := other))',
                                      'store(group, "[REDACTED]", text)', 'store = another'])
def test_missing_or_ambiguous_context_stops_following_comparisons(tmp_path, unknown):
    line = '        store(group, "meeting", text)'
    rec = inspect(tmp_path, DOCUMENTS.replace(line, '\n'.join([line, line, line])))
    path = checked_path(rec, rec["sample_sha256"])
    first = path["roles"]["writer_call"]
    if unknown is None:
        del rec["line_map"][first + 1]
    else:
        rec["line_map"][first + 1] = "        " + unknown
    review = compare_calls(rec, path)
    assert not review["calls"] and review["unresolved_lines"] == [first + 1, first + 2]


def test_unsupported_basename_expression_gives_no_comparison(tmp_path):
    line = '        store(group, "meeting", text)'
    rec = inspect(tmp_path, DOCUMENTS.replace(line, line + '\n' + line))
    path = checked_path(rec, rec["sample_sha256"])
    n = path["roles"]["open"]
    rec["line_map"][n] = rec["line_map"][n].replace("{title}", "{title!r}")
    assert compare_calls(rec, path) is None


@pytest.mark.parametrize(("before", "same"), [(True, True), (False, True), (False, False)])
def test_order_and_operand_of_adjacent_cleanup(tmp_path, before, same):
    pack = '    shutil.make_archive(base + "/output", "zip", base + "/reports")'
    cleanup = '    try:\n        os.remove(base + "/reports")\n    except OSError:\n        pass'
    if not same:
        cleanup = cleanup.replace("/reports", "/other")
    code = "import os\n" + DOCUMENTS.replace(pack, "\n".join((cleanup, pack) if before else (pack, cleanup)))
    rec = inspect(tmp_path, code)
    records = {rec["evidence_id"]: rec}
    graph = ledger(records, rec["sample_sha256"])
    edge = next(e for e in graph["edges"] if e["id"] == "write-archive")
    assert edge["status"] == "partial"
    view = archive_cleanup_review(records, graph, rec["sample_sha256"], terminal=True)
    assert view["origin"] == "terminal" and view["in_try"]
    assert (view["remove_line"] < view["archive_line"]) == before
    assert (view["remove_operand_sha256"] == view["archive_operand_sha256"]) == same
    assert len(view["refs"]) == 4
    saved = edge.pop("archive_cleanup")
    assert archive_cleanup_review(records, graph, rec["sample_sha256"], terminal=True)["origin"] == "journal_replay"
    # A missing line in the protected range must not resurrect a saved comparison.
    del rec["line_map"][view["remove_line"]]
    assert archive_cleanup_review(records, graph, rec["sample_sha256"], terminal=True) is None
    edge["archive_cleanup"] = saved
    with pytest.raises(ValueError, match="Thứ tự"):
        archive_cleanup_review(records, graph, rec["sample_sha256"], terminal=True)
