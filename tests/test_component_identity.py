from copy import deepcopy

import pytest

from stealer_agent.component_identity import (
    COMPILER_PURPOSE,
    PURPOSE,
    REGBROWSERS_PURPOSE,
    V2,
    V4,
    VERSION,
    assess,
    compiler_site,
    regbrowsers_site,
    service_site,
    verify_record,
)


DIGEST = "1" * 64


def tiny_case():
    # Unit tests of the decision gate. Real Windows/ILSpy runs are graded separately.
    evidence = {"ev": {"tool":"decompile_dotnet", "status":"ok", "sample_sha256":DIGEST,
                       "output_sha256":"2"*64, "line_map":{
                           10:"IChannel ch = (IChannel)(object)new AddInIpcChannel(settings, client, server);",
                           11:"ChannelServices.RegisterChannel(ch, false);",
                           12:'RemotingServices.Marshal((MarshalByRefObject)service, "AddInServer");'}}}
    reference = {"filename":"AddInProcess32.exe", "bytes":200, "sha256":DIGEST,
                 "certificate_thumbprint":"A"*40, "os_binary":True, "signature_type":"Catalog",
                 "signature_status":"Valid", "signer":"CN=Microsoft Windows, O=Microsoft Corporation"}
    report = {"claims":[{"kind":"behavior"}], "rejected_claims":[], "verdict":"inconclusive", "verdict_support":{}}
    facts = {"format":"PE .NET", "sha256":DIGEST, "size_bytes":200}
    return report, evidence, facts, reference


@pytest.mark.parametrize("change", [
    {"sha256":"0"*64}, {"bytes":199}, {"signature_type":"Authenticode"}, {"signature_status":"HashMismatch"},
    {"signer":"CN=Microsoft Windows, O=Microsoft Corporation 2"}, {"os_binary":False}, {"filename":"other.exe"},
])
def test_known_name_or_purpose_does_not_override_catalog(change):
    report, evidence, facts, ref = tiny_case()
    result = assess(report, evidence, facts, [{**ref, **change}], None)
    assert result["status"] == "no_reference_match" and result["refs"] == []


@pytest.mark.parametrize("change", [
    {"verdict":"suspicious"}, {"rejected_claims":[{}]}, {"verdict_support":{"send":["C1"]}},
    {"claims":[{"kind":"attack"}]}, {"claims":[]},
])
def test_catalog_match_preserves_behavior_review(change):
    report, evidence, facts, ref = tiny_case()
    assert assess({**report, **change}, evidence, facts, [ref], None)["status"] == "behavior_requires_review"


def test_service_registration_must_use_channel_created_at_previous_line():
    report, evidence, facts, ref = tiny_case()
    evidence["ev"]["line_map"][11] = "ChannelServices.RegisterChannel(other, false);"
    assert assess(report, evidence, facts, [ref], None)["status"] == "function_unverified"
    assert service_site(evidence, DIGEST) is None


def test_review_checks_exact_lines_and_replays_without_inference():
    report, evidence, facts, ref = tiny_case()
    events = []
    answer = {"purpose":PURPOSE, "registration_line":11, "publication_line":12}
    def reviewed(messages, schema, phase, rows):
        events.extend([{"event":"model_request", "step":3, "phase":phase, "messages":messages,
                        "schema":schema, "evidence":rows},
                       {"event":"model_response", "step":3, "phase":phase, "action":answer}])
        return answer
    proof = assess(report, evidence, facts, [ref], reviewed)
    assert proof["status"] == "verified_component"
    assert assess(report, evidence, facts, [ref], lambda *_: {**answer, "publication_line":10})["status"] == "function_unverified"
    result = {"analysis":{**report, "verdict":"benign", "component_assessment":proof},
              "file_facts":facts, "sample_sha256":DIGEST}
    events.append({"event":"component_assessment", "assessment":proof})
    verify_record(result, evidence, events)
    changed = deepcopy(events)
    changed[0]["evidence"][1]["text"] = "Different evidence"
    with pytest.raises(ValueError):
        verify_record(result, evidence, changed)


@pytest.mark.parametrize("version", [V2, VERSION])
@pytest.mark.parametrize("second_api, expected", [
    ("RemotingServices.Marshal", "verified_component"),
    ("EventLog.WriteEntry", "function_unverified"),
])
def test_glossary_review_replays_both_calls(second_api, expected, version):
    report, evidence, facts, ref = tiny_case()
    events = []
    first = {"registration_line": 11, "publication_line": 12, "purpose": "register_event_log"}
    review = {**first, "purpose": PURPOSE, "registration_api": "ChannelServices.RegisterChannel",
              "publication_api": second_api}
    def record(messages, schema, phase, rows):
        if phase == "component_api_review":
            import json
            prompt = json.loads(messages[-1]["content"])
            if version == VERSION:
                assert prompt["response_schema"] == schema
                assert set(prompt["purpose_choices"]) == set(schema["properties"]["purpose"]["enum"])
                assert schema["properties"]["registration_line"]["enum"] == [0, 10, 11, 12]
            else:
                assert set(prompt) == {"api_glossary", "code"}
        answer = {"component_function": first, "component_api_review": review}[phase]
        events.extend([{"event": "model_request", "step": 4, "phase": phase, "messages": messages,
                        "schema": schema, "evidence": rows},
                       {"event": "model_response", "step": 4, "phase": phase, "action": answer}])
        return answer

    proof = assess(report, evidence, facts, [ref], record, method=version)
    assert proof["status"] == expected and proof["api_review"] == review
    final = "benign" if expected == "verified_component" else "inconclusive"
    result = {"analysis": {**report, "verdict": final, "component_assessment": proof},
              "file_facts": facts, "sample_sha256": DIGEST}
    events.append({"event": "component_assessment", "assessment": proof})
    verify_record(result, evidence, events)
    with pytest.raises(ValueError):
        verify_record(result, evidence, events[2:])
    altered = deepcopy(events)
    altered[2]["messages"][1]["content"] += "changed"
    with pytest.raises(ValueError):
        verify_record(result, evidence, altered)


def test_replay_preserves_python_inconclusive_after_both_source_tools_fail():
    report, _, facts, ref = tiny_case()
    facts["format"] = "PE"
    proof = assess(report, {}, facts, [ref], None)
    result = {"analysis": {**report, "send_recovery": {"prior_verdict": "suspicious"},
                           "component_assessment": proof}, "file_facts": facts, "sample_sha256": DIGEST,
              "acceptance": {"python_source_decompiled": False, "python_candidate_source_decoded": False}}
    events = [{"event": "component_assessment", "assessment": proof}]
    verify_record(result, {}, events)
    result["acceptance"]["python_candidate_source_decoded"] = True
    with pytest.raises(ValueError):
        verify_record(result, {}, events)


def test_aspnet_compiler_catalog_and_function_verify_to_benign():
    evidence = {
        "ev": {
            "tool": "decompile_dotnet",
            "status": "ok",
            "sample_sha256": DIGEST,
            "output_sha256": "3" * 64,
            "line_map": {
                40: "ClientBuildManager cbm = new ClientBuildManager(virtualDir, physicalDir, targetDir, param);",
                41: "cbm.PrecompileApplication(callback);",
            },
        }
    }
    ref = {
        "filename": "aspnet_compiler.exe",
        "bytes": 45056,
        "sha256": DIGEST,
        "certificate_thumbprint": "B" * 40,
        "os_binary": True,
        "signature_type": "Catalog",
        "signature_status": "Valid",
        "signer": "CN=Microsoft Windows, O=Microsoft Corporation",
    }
    report = {"claims": [{"kind": "behavior"}], "rejected_claims": [], "verdict": "inconclusive", "verdict_support": {}}
    facts = {"format": "PE .NET", "sha256": DIGEST, "size_bytes": 45056}

    assert compiler_site(evidence, DIGEST) is not None
    events = []
    answer = {"purpose": COMPILER_PURPOSE, "manager_line": 40, "compile_line": 41}

    def reviewed(messages, schema, phase, rows):
        events.extend([
            {"event": "model_request", "step": 5, "phase": phase, "messages": messages, "schema": schema, "evidence": rows},
            {"event": "model_response", "step": 5, "phase": phase, "action": answer},
        ])
        return answer

    proof = assess(report, evidence, facts, [ref], reviewed, method=V4)
    assert proof["status"] == "verified_component"
    # Wrong line or insufficient verdict must remain unverified.
    assert assess(report, evidence, facts, [ref], lambda *_: {**answer, "compile_line": 40}, method=V4)["status"] == "function_unverified"
    assert assess({**report, "claims": [{"kind": "ioc"}]}, evidence, facts, [ref], None, method=V4)["status"] == "behavior_requires_review"

    result = {"analysis": {**report, "verdict": "benign", "component_assessment": proof}, "file_facts": facts, "sample_sha256": DIGEST}
    events.append({"event": "component_assessment", "assessment": proof})
    verify_record(result, evidence, events)


def test_aspnet_regbrowsers_verifies_browser_enumeration_and_registration():
    evidence = {
        "ev": {
            "tool": "decompile_dotnet",
            "status": "ok",
            "sample_sha256": DIGEST,
            "output_sha256": "4" * 64,
            "line_map": {
                264: 'FileInfo[] files = directoryInfo.GetFiles("*.browser");',
                265: "BrowserCapabilitiesCodeGenerator generator = new BrowserCapabilitiesCodeGenerator();",
            },
        }
    }
    ref = {
        "filename": "aspnet_regbrowsers.exe",
        "bytes": 32768,
        "sha256": DIGEST,
        "certificate_thumbprint": "C" * 40,
        "os_binary": True,
        "signature_type": "Catalog",
        "signature_status": "Valid",
        "signer": "CN=Microsoft Windows, O=Microsoft Corporation",
    }
    report = {"claims": [{"kind": "behavior"}], "rejected_claims": [], "verdict": "inconclusive", "verdict_support": {}}
    facts = {"format": "PE .NET", "sha256": DIGEST, "size_bytes": 32768}

    assert regbrowsers_site(evidence, DIGEST) is not None
    answer = {"purpose": REGBROWSERS_PURPOSE, "enumeration_line": 264, "registration_line": 265}
    proof = assess(report, evidence, facts, [ref], lambda *_: answer)
    assert proof["status"] == "verified_component"

    # Unbound variable in compiler_site must reject.
    broken = deepcopy(evidence)
    broken["ev"]["line_map"] = {
        40: "ClientBuildManager cbm = new ClientBuildManager(v, p, t, param);",
        41: "other.PrecompileApplication(callback);",
    }
    assert compiler_site(broken, DIGEST) is None


def test_precompiler_reuses_only_the_proven_manager_binding():
    for receiver in ("_manager", "this._manager"):
        lines = {8: f"{receiver} = new ClientBuildManager(a, b, c, options);",
                 9: f"{receiver}.PrecompileApplication(callback);"}
        records = {"ev": {"tool": "decompile_dotnet", "status": "ok", "sample_sha256": DIGEST,
                          "output_sha256": "3" * 64, "line_map": lines}}
        assert compiler_site(records, DIGEST)[2:] == (8, 9)
        assert compiler_site(records, DIGEST, allow_assignment=False) is None
        lines[10] = lines[9]
        lines[9] = f"{receiver} = other;"
        assert compiler_site(records, DIGEST) is None
        lines[9] = "different.PrecompileApplication(callback);"
        del lines[10]
        assert compiler_site(records, DIGEST) is None
