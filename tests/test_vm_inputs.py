import json
from hashlib import sha256
import pytest

from stealer_agent.journal import canonical
from stealer_agent.sample_binding import SampleBinding
from stealer_agent.vm_inputs import KIND, observed_identity, records, register


class IdentificationPages:
    """Contract double for file admission tests only."""
    def __init__(self, name="a.exe", digest="1" * 64):
        facts = {"sha256": digest, "size_bytes": 1200, "is_dotnet": False, "format": "PE",
                 "pyinstaller_cookie_present": True}
        lines = [{"line": i, "source_line": i, "text": text}
                 for i, text in enumerate(json.dumps(facts, indent=2).splitlines(), 1)]
        shared = {"status": "ok", "tool": "identify", "sample": name, "sample_sha256": digest,
                  "evidence_id": "ev_" + "1"*16, "output_sha256": sha256(canonical(lines)).hexdigest(),
                  "page_count": 2, "total_lines": len(lines), "backend": "unit-test"}
        self.pages = [{**shared, "page": 0, "lines": lines[:2]}, {**shared, "page": 1, "lines": lines[2:]}]
        self.inspected = False

    def inspect(self):
        self.inspected = True

    def call(self, action, args):
        assert self.inspected
        return self.pages[0 if action == "identify" else args["page"]]


def test_new_input_is_idempotent_unlabelled_and_bound_to_all_pages(tmp_path):
    vm = IdentificationPages()
    req = {"sample": "a.exe", "sha256": "1" * 64}
    initial = register(tmp_path, req, vm, {})
    assert initial == register(tmp_path, req, vm, {})
    assert records(tmp_path)["a.exe"]["evidence_kind"] == KIND
    with pytest.raises(ValueError):
        register(tmp_path, {**req, "sha256": "2"*64}, IdentificationPages(digest="2"*64), {})
    with pytest.raises(ValueError):
        register(tmp_path, {**req, "label": "benign"}, vm, {})
    with pytest.raises(ValueError):
        register(tmp_path, req, vm, {"A.EXE": {}})
    assert records(tmp_path)["a.exe"]["sha256"] == "1"*64


def test_substituted_page_is_rejected_before_persistence(tmp_path):
    vm = IdentificationPages()
    vm.pages[1]["lines"][0]["text"] = '"size_bytes":999,'
    with pytest.raises(ValueError):
        register(tmp_path, {"sample":"a.exe","sha256":"1"*64}, vm, {})
    assert records(tmp_path) == {}


def test_generic_filenames_and_multi_page_identity():
    assert not SampleBinding("a.exe").contains_registry_data("Analyze case.bin")
    assert SampleBinding("a.exe").contains_registry_data("open A.EXE")
    assert SampleBinding("case.bin").alias != "case.bin"
    obs = IdentificationPages().pages[0]
    facts = {"sha256":obs["sample_sha256"], "is_dotnet":False, "format":"PE", "size_bytes":1200,
             "pyinstaller_cookie_present":True}
    assert observed_identity({**obs, "identity_facts":facts})["pyinstaller_cookie_present"]
    with pytest.raises(RuntimeError):
        observed_identity({**obs, "identity_facts":{**facts, "sha256":"0"*64}})


def test_routing_hint_must_match_complete_vm_output(tmp_path):
    vm = IdentificationPages()
    vm.pages[0]["identity_facts"] = {"format": "PE .NET", "is_dotnet": True}
    with pytest.raises(ValueError, match="định tuyến"):
        register(tmp_path, {"sample": "a.exe", "sha256": "1"*64}, vm, {})
    assert records(tmp_path) == {}
