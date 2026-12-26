"""Only parse inert source text. Use the same operation extractor as the lab."""
import pytest

from stealer_agent.grounding import validate_report
from stealer_agent.path_roles import REASON, file_type_conflict
from vm_tools.evidence import EvidenceStore
from vm_tools.operation_facts import extract_operations


SHA = "c" * 64
CLAIM = "The script attempts to delete a file named 'notes' in the output directory."


def example(tmp_path, root="base + '/notes'", target="base + '/notes'", member="remove"):
    text = ("import shutil\nimport os\n"
            f"shutil.make_archive(base + '/notes', 'zip', {root})\n"
            f"os.{member}({target})")
    store = EvidenceStore(tmp_path)
    page = store.add(sample="example.txt", sample_sha256=SHA, tool="decompile_python",
                     backend="test", text=text)
    eid = page["evidence_id"]
    record = store.get(eid, SHA)
    record["operation_facts"] = extract_operations(record)["facts"]
    record["line_map"] = dict(enumerate(text.splitlines(), 1))
    ref = {"evidence_id": eid, "line": 4, "quote": record["line_map"][4]}
    claim = {"id": "C1", "kind": "behavior", "text": CLAIM, "evidence": [ref], "value": "", "technique_id": ""}
    return claim, record


def test_report_uses_the_root_outside_the_citation_but_preserves_the_draft(tmp_path):
    claim, record = example(tmp_path)
    raw = {"claims": [claim], "verdict_claim_ids": ["C1"], "verdict": "suspicious", "limitations": []}
    evidence = {record["evidence_id"]: record}
    result = validate_report(raw, evidence, SHA)
    rejected, = result["rejected_claims"]
    assert rejected["claim"] == claim
    assert rejected["reasons"] == [REASON]
    assert rejected["path_conflict"] == {"archive_line": 3, "remove_line": 4, "evidence_id": record["evidence_id"]}
    assert result["verdict"] == "inconclusive" and not result["claims"]
    assert validate_report(raw, evidence, SHA, check_details=False)["claims"] == [claim]


@pytest.mark.parametrize("root, target, member, expected", [
    ("'notes'", "'notes'", "unlink", True),
    ("base + '/other'", "base + '/notes'", "remove", False),
    ("base + '/notes'", "second + '/notes'", "remove", False),
    ("base + '/notes'", "base + '/notes.txt'", "remove", False),
    ("base + 'notes'", "base + 'notes'", "remove", False),
    ("base + '/notes'", "base + '/notes'", "stat", False),
    ("get_dir()", "get_dir()", "remove", False),
])
def test_root_and_target_have_to_match_the_complete_expression(tmp_path, root, target, member, expected):
    claim, record = example(tmp_path, root, target, member)
    assert bool(file_type_conflict(claim, {record["evidence_id"]: record}, SHA)) == expected


@pytest.mark.parametrize("text", [
    "Attempts to delete the directory named 'notes'.", "Calls os.remove on the path 'notes'.",
    "The script never removes a file named 'notes'.", "Deletes a file named 'report'.",
])
def test_unrelated_claim_is_untouched(tmp_path, text):
    claim, record = example(tmp_path)
    claim["text"] = text
    assert file_type_conflict(claim, {record["evidence_id"]: record}, SHA) is None


@pytest.mark.parametrize("change", ["sample", "digest", "line", "hidden", "fact", "ambiguous"])
def test_incomplete_or_inconsistent_evidence_cannot_trigger_filter(tmp_path, change):
    claim, record = example(tmp_path)
    if change == "sample":
        record["sample_sha256"] = "e" * 64
    elif change == "digest":
        record["output_sha256"] = "f" * 64
    elif change == "line":
        record["line_map"][3] = "shutil.make_archive('notes', 'zip', 'data')"
    elif change == "hidden":
        del record["line_map"][1]
    elif change == "fact":
        record["operation_facts"][0]["fact_id"] = "op_invalid"
    else:
        record["line_map"][5] = record["line_map"][4]
        claim["evidence"].append({**claim["evidence"][0], "line": 5})
    assert file_type_conflict(claim, {record["evidence_id"]: record}, SHA) is None
