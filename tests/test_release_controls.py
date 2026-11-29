from copy import deepcopy
import json

import pytest

from eval import release_scan, release_verdict
from stealer_agent.contracts import decision_schema, validate_action
from stealer_agent.engine import limit_type_verdict
from vm_tools.type_catalog import candidates


def test_scoped_type_alone_cannot_establish_a_benign_file():
    report = {'verdict': 'benign', 'limitations': [], 'component_assessment': None}
    limit_type_verdict(report, 'Vendor.Program')
    assert report['verdict'] == 'inconclusive' and report['limitations']
    report.update(verdict='benign', component_assessment={'status': 'verified_component'})
    limit_type_verdict(report, 'Vendor.Program')
    assert report['verdict'] == 'benign'


def test_catalog_contains_only_real_qualified_classes_and_binds_the_next_request():
    listing = "\n".join(["Class Vendor.Program", "Class Invalid Type", "Struct Vendor.Point"]
                        + [f"Class Vendor.Type{n:03}" for n in range(50)])
    names = candidates(listing)
    assert len(names) == len(set(names)) == 16
    assert names[0] == "Vendor.Program"
    assert all("Class " + name in listing.splitlines() for name in names)
    branches = decision_schema("case.bin",["decompile_dotnet"],[],False,dotnet_types=names)["anyOf"]
    args = branches[0]["properties"]["arguments"]
    assert args["properties"]["type_name"] == {"enum":names} and "type_name" in args["required"]
    initial = decision_schema("case.bin",["decompile_dotnet"],[],False)["anyOf"][0]
    assert "type_name" not in initial["properties"]["arguments"]["properties"]


def test_single_file_scan_does_not_accept_a_profile_or_second_file():
    call = {"action":"test_yara","arguments":{"sample":"case.bin","rule":"rule check { condition: true }",
                                             "corpus":"sample"},"reason":"test","report":None}
    validate_action(call)
    call["arguments"]["profile"] = "real-v3"
    with pytest.raises(ValueError):
        validate_action(call)
    data = json.loads(release_scan.PUBLIC.read_bytes())
    counts = release_scan.score(data)
    assert all(c["negatives"] == 2 and c["tpr"] is None for c in counts.values())
    arm = next(iter(data["rows"][0]["scans"].values()))
    arm["scan"]["results"].append(deepcopy(arm["scan"]["results"][0]))
    arm["repeat"] = deepcopy(arm["scan"])
    with pytest.raises(ValueError):
        release_scan.score(data)


def test_first_attempts_count_abstentions_and_cannot_swap_labels():
    data = json.loads(release_verdict.PUBLIC.read_bytes())
    result = release_verdict.score(data)
    assert result["attempts"] == 2 and result["correct"] == 0
    data["rows"][0]["reference_verdict"] = "inconclusive"
    with pytest.raises(ValueError):
        release_verdict.score(data)
