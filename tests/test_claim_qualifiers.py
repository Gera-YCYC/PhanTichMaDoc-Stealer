"""Inert examples isolate errors in the interpretation of cited text."""
import json

import pytest

from stealer_agent.claim_qualifiers import unsupported_detail
from stealer_agent.copy_source import contradicts_copy_source
from stealer_agent.evidence_cards import create_card_report
from stealer_agent.journal import Journal, verify_journal


@pytest.mark.parametrize("text, quote, expected", [
    ("Reads from the Local Cache SQLite table.", "db.execute('SELECT city FROM stations')",
     "unverified_sql_table"),
    ("Queries the 'stations' table.", "db.execute('SELECT city FROM main.[stations]')", None),
    ("Queries the 'time zones' table.", 'SELECT city FROM "Time Zones"', None),
    ("Reads the 'items' table.", 'reader.ReadTable("items");', None),
    ("Reads the 'items' table.", 'reader.ReadTable("cities");', "unverified_sql_table"),
    ("Opens the Local Cache SQLite database.", "SELECT city FROM stations", None),
    ("Reads a file from the current directory.", "// getcwd()\nRead(path);", "unverified_current_directory"),
    ("Reads a file from the current directory.", "Read(Path.Combine(Environment.CurrentDirectory, name));", None),
    ("It is unclear whether the file is in the current directory.", "Read(name);", None),
    ("Calls Log with the message '42'.", 'Log("42", String.Format(pattern, value));', "unverified_message_role"),
    ("Calls Log with the message '42'.", 'Log("42");', None),
    ("Writes to the console using the Resources.Title string.", "Render(Resources.Title);\nConsole.Write(tag);",
     "unverified_output_source"),
    ("Writes to the console using Resources.Title.", 'Console.WriteLine("{0}", Resources.Title);', None),
])
def test_claim_qualifiers(text, quote, expected):
    claim = {"kind": "behavior", "text": text, "evidence": [{"quote": quote}]}
    assert unsupported_detail(claim) == expected


@pytest.mark.parametrize("source, expected", [
    ("cache = f'{root}/cities.csv'\nshutil.copy(cache, root + '/cache')", True),
    ("cache = 'cities.csv'\nshutil.copy2(cache, 'cache')", True),
    ("cache = 'cache'\nshutil.copy(cache, 'cache')", False),
    ("cache = selected_path\nshutil.copy(cache, 'cache')", False),
    ("cache = f'{root}/{name}'\nshutil.copy(cache, 'cache')", False),
    ("cache = 'cities.csv'\nshutil.copy(other, 'cache')", False),
    ("cache = 'cities.csv'\nif condition:\n    cache = 'cache'\nshutil.copy(cache, 'cache')", False),
    ("cache = 'cities.csv'\nshutil.copy(cache, 'backup')", False),
    ("cache = 'cities.csv'\nshutil.copy(cache,", False),
    ("cache = 'cities.csv'\ndef another():\n    shutil.copy(cache, 'cache')", False),
])
def test_copy_check_requires_explicit_assignment_and_destination(source, expected):
    claim = {"kind": "behavior", "text": "Copies a file named 'cache' to another directory.",
             "evidence": [{"quote": source}]}
    assert contradicts_copy_source(claim) is expected
    claim["text"] = "Copies the source into a file named 'cache'."
    assert not contradicts_copy_source(claim)


def test_same_model_approval_cannot_send_unsupported_detail_to_verdict(tmp_path):
    source = {"ev_" + "c" * 16: {"status": "ok", "sample_sha256": "a" * 64,
              "tool": "decompile_python", "focus_groups": [[1]],
              "line_map": {1: "db.execute('SELECT city FROM stations')"}}}
    candidates = [{"kind": "behavior", "text": "Queries the 'weather' table."},
                  {"kind": "behavior", "text": "Queries the 'stations' table."}]
    journal = Journal(tmp_path / "case")
    seen = []

    def answer(messages, schema, phase, exposure):
        if phase == "card_generate":
            return {"claims": candidates, "supplemental_claims": []}
        if phase == "card_verdict":
            seen.extend(item["id"] for item in json.loads(messages[-1]["content"]))
            return {"verdict": "inconclusive", "verdict_claim_ids": [], "sensitive_collection_claim_ids": [],
                    "outbound_transfer_claim_ids": [], "data_link_claim_ids": []}
        return {"supported": True, "reason": "A query appears."}

    draft, result = create_card_report(source, "a" * 64, answer, journal, max_cards=1)
    assert seen == ["C2"]
    assert [item["id"] for item in draft["claims"]] == ["C1", "C2"]
    assert result["rejected_claims"][0]["reasons"] == ["unverified_sql_table"]
    assert verify_journal(journal.path)
    events = [json.loads(row) for row in journal.path.read_bytes().splitlines()]
    assert [e["claim_id"] for e in events if e["event"] == "claim_detail_rejected"] == ["C1"]
