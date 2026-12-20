"""Measure the MIME selection fix on a frozen set of VM requests, without exporting source."""
from hashlib import sha256
import re

from eval.vm_input_runs import require
from scripts.replay_card_report import reconstruct
from stealer_agent.investigation import exfiltration_chains, ledger
from stealer_agent.journal import canonical


def links(evidence, digest):
    graph = ledger(evidence, digest)
    edges = {item["id"]: item for item in graph["edges"]}
    return {
        "write_archive": edges["write-archive"]["status"],
        "unresolved": edges["write-archive"].get("path_check", {}).get("unresolved"),
        "archive_message": edges["archive-message"]["status"],
        "message_send": edges["message-send"]["status"],
        "complete_paths": len(exfiltration_chains(graph, evidence, digest)),
    }


def compare(original, current, extra, digest, files):
    prior = reconstruct(original)
    changes = []
    for entry in extra:
        refs = entry["evidence"]
        changes.append({"operation": entry["operation"],
                        "lines": [[ref["line"], ref["end_line"]] for ref in refs]})
    return {
        "source_files": len(files),
        "source_digest": sha256(canonical(files)).hexdigest(),
        "sites": changes,
        "before": links(prior, digest),
        "after": links(current, digest),
    }


def validate(data, review, profile):
    """Public cross-check for this experiment. Exact responses need the private journal."""
    check = data["archive_check"]
    require(check["source_files"] > 0 and re.fullmatch("[0-9a-f]{64}", check["source_digest"]), "Missing source inventory")
    python = data["cases"]["python"]
    original = review["cases"]["python"]
    require(original["run"] == python["source_run"], "Different Python run")
    units = {unit["id"]: unit for unit in profile["units"]}
    operations = {"mime_attach": "PY24-A20", "mime_serialize": "PY24-A21"}
    additions = {item["operation"]: item for item in python["added"]}
    require(set(additions) == set(operations) and len(python["added"]) == len(check["sites"]) == 2
            and not data["cases"]["gomorrah"]["added"], "Unexpected archive operations")
    expected = {}
    for op, key in operations.items():
        ranges = units[key]["source_references"]
        expected[op] = ranges[0]["line"], ranges[-1]["end_line"]
    seen = set()
    for site in check["sites"]:
        op, lines = site["operation"], site["lines"]
        require(op in operations and op not in seen and len(lines) == 3, "Unexpected MIME site")
        seen.add(op)
        constructor, call = expected[op]
        require(lines[1:] == [[constructor, constructor], [call, call]]
                and 0 < lines[0][0] <= lines[0][1] < constructor
                and additions[op]["line"] == call and type(additions[op]["selected"]) is bool,
                "Different MIME source rows")
    require(check["sites"][0]["lines"][:2] == check["sites"][1]["lines"][:2], "Different MIME bindings")
    require(check["before"]["message_send"] == "partial" and check["after"]["message_send"] == "supported",
            "Unexpected message link")
    for side in (check["before"], check["after"]):
        require(side["archive_message"] == "supported" and side["write_archive"] == "partial"
                and side["unresolved"] == "file_presence_at_archive_time" and side["complete_paths"] == 0,
                "Unsupported complete path")
    covered = {item["unit"] for item in python["covered_gaps"] if item["after"]}
    for key in operations.values():
        needed = {n for span in units[key]["source_references"]
                  for n in range(span["line"], span["end_line"] + 1)}
        in_flow = any(flow["selected"] and needed <= {
            n for start, end in flow["ranges"] for n in range(start, end + 1)
        } for flow in python["flow"])
        require(in_flow == (key in covered), "MIME coverage differs from selected spans")
    for case in data["cases"].values():
        require(case["model_calls"] >= len(case["flow"]) and all(
            type(flow["selected"]) is bool and all(0 < start <= end for start, end in flow["ranges"])
            for flow in case["flow"]), "Invalid review decisions")


def dashboard(data):
    row = data["cases"]["python"]
    check = data["archive_check"]
    votes = {item["operation"]: item["selected"] for item in row["added"]}
    return {
        "run": row["source_run"],
        "before": row["eligible_before"],
        "after": row["eligible_after"],
        "searches": row["searches"],
        "sites": [{**site, "selected": votes[site["operation"]]} for site in check["sites"]],
        "flows": [item for item in row["flow"] if item["route"] in {"attachment_payload", "attachment_to_send"}],
        "message_send": check["after"]["message_send"],
        "write_archive": check["after"]["write_archive"],
    }
