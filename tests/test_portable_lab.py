"""Check handoff invariants without a guest, model, or external downloads."""
from hashlib import sha256
import json
from pathlib import Path

import pytest

from scripts.fetch_setup_assets import UBUNTU, setup_asset
from scripts.win10_lab import ROOT, runtime_files, source_id
from stealer_agent.demo_samples import RICH_SAMPLE, RICH_SHA256


def test_guest_inventory_contains_only_public_runtime_and_clean_control(tmp_path):
    files = runtime_files(ROOT)
    for path in files:
        name = path.relative_to(ROOT)
        assert name.parts[0] in {'scripts', 'config', 'stealer_agent', 'vm_tools', 'fixtures', 'training'}
        assert path.suffix in {'.json', '.py', '.md'}
        copy = tmp_path / name
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(path.read_bytes())
    assert sha256((tmp_path / 'fixtures/safe/rich_reference' / RICH_SAMPLE).read_bytes()).hexdigest() == RICH_SHA256
    assert source_id(tmp_path) == source_id(ROOT)
    (tmp_path / 'config/lab.token').write_text("local test only")
    assert source_id(tmp_path) == source_id(ROOT)
    (tmp_path / 'vm_tools/server.py').write_text("changed")
    assert source_id(tmp_path) != source_id(ROOT)


def test_portable_install_locks():
    config = ROOT / 'config'
    rows = json.loads((config / 'win10-tools.lock.json').read_bytes())['assets']
    assert len({r['path'] for r in rows}) == len(rows)
    for row in rows:
        assert row['url'].startswith('https://')
        assert row['bytes'] > 0 and len(bytes.fromhex(row['sha256'])) == 32
        assert '..' not in Path(row['path']).parts
    assert all('sample' not in row['path'] for row in rows)
    host = json.loads((config / 'host.web.example.json').read_bytes())
    vm = json.loads((config / 'vm.example.json').read_bytes())
    assert host['tool_server_url'] == f"http://{vm['bind_host']}:{vm['port']}"
    assert all(v is False for v in vm['isolation_attestation'].values())


def test_cached_ubuntu_disk_requires_original_digest(tmp_path):
    disk = tmp_path / UBUNTU
    disk.write_bytes(b"check")
    item = dict(path=UBUNTU, bytes=5, sha256=sha256(disk.read_bytes()).hexdigest())
    assert setup_asset(item, tmp_path, verify_only=True) == disk
    disk.write_bytes(b"error")
    with pytest.raises(ValueError, match="mismatch"):
        setup_asset(item, tmp_path)
