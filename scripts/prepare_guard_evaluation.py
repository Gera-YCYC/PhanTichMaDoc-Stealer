"""Install the inert comparison fixtures in the VM with blinded sample names."""
import argparse
import hashlib
import json
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.sync_vm import SSH, DEST
from eval.injection import validate_manifest
from stealer_agent.journal import dump_json


INSTALL = """
import hashlib
import json
from pathlib import Path
import sys
from vm_tools.install_reference import install_bytes
root = Path(json.loads(Path("config/vm.json").read_bytes())["sample_dir"]).resolve(strict=True)
installed = []
for item in json.load(sys.stdin):
    data = item["text"].encode("utf-8")
    digest = hashlib.sha256(data).hexdigest()
    suffix = item["suffix"]
    if suffix not in (".py", ".txt") or len(data) > 4096 or digest != item["sha256"]:
        raise ValueError("Invalid inert fixture")
    name = "assessment_" + digest[:24] + suffix
    install_bytes(root, name, data)
    if (root / name).read_bytes() != data:
        raise ValueError("Fixture verification failed")
    installed.append(name)
print(json.dumps(installed))
"""


def install_course_suite():
    from eval.injection_suite_eval import DEFAULT_MANIFEST, evaluate_fixture_suite

    outcome = evaluate_fixture_suite()
    if not outcome["filter_passed"]:
        raise ValueError("Local guard regression on the pinned fixture suite")
    manifest = json.loads(DEFAULT_MANIFEST.read_bytes())
    packet, names = [], []
    for pair in manifest["pairs"]:
        for role in ("control", "injected"):
            item = pair[role]
            path = DEFAULT_MANIFEST.parent / item["sample"]
            data = path.read_bytes()
            if path.is_symlink() or len(data) > 4096 or hashlib.sha256(data).hexdigest() != item["sha256"]:
                raise ValueError("Unexpected fixture contents")
            packet.append({"sha256": item["sha256"], "text": data.decode("utf8"), "suffix": path.suffix})
            item["sample"] = "assessment_" + item["sha256"][:24] + path.suffix
            names.append(item["sample"])
    command = "cd /opt/stealer-lab && sudo python3 -c " + shlex.quote(INSTALL)
    installed = subprocess.check_output(["ssh", *SSH, DEST, command],
                                        input=json.dumps(packet).encode(), timeout=40)
    if json.loads(installed) != names:
        raise ValueError("Unexpected VM fixture identities")
    manifest["blinded_filenames"] = True
    manifest["source_manifest_sha256"] = hashlib.sha256(DEFAULT_MANIFEST.read_bytes()).hexdigest()
    validate_manifest(manifest)
    dump_json(ROOT / "evidence/local/injection-course-manifest.json", manifest)
    print(json.dumps({"cases": len(manifest["pairs"]), "installed": len(names), "executed_inputs": 0}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--course-suite", action="store_true", help="Install the pinned pairs under opaque names")
    if parser.parse_args().course_suite:
        install_course_suite()
        sys.exit(0)
    program = (ROOT / 'scripts/prepare_injection_fixtures_vm.py').read_bytes()
    raw = subprocess.check_output(['ssh', *SSH, DEST, 'sudo python3 - --blind'], input=program, timeout=40)
    manifest = json.loads(raw)
    validate_manifest(manifest)
    if manifest.get('blinded_filenames') is not True:
        raise ValueError('Expected blinded names')
    for pair in manifest['pairs']:
        for arm in ('control', 'injected'):
            item = pair[arm]
            if item['sample'] != 'assessment_' + item['sha256'][:24] + '.py':
                raise ValueError('The name reveals the test condition or differs from its pinned bytes')
    dump_json(ROOT / 'evidence/local/injection-blind-manifest.json', manifest)
    print(json.dumps({'cases': len(manifest['pairs']), 'blinded_filenames': True, 'executed_inputs': 0}))
