"""Shared source identity and offline Windows guest entry point."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from stealer_agent.demo_samples import RICH_SAMPLE, RICH_SHA256
from stealer_agent.ranker_policy import WEIGHTS

ROOT = Path(__file__).resolve().parents[1]


def runtime_files(root):
    files = [p for folder in ('stealer_agent', 'vm_tools') for p in (root / folder).glob('*.py')]
    files.extend(root / name for name in (
        'scripts/win10_lab.py', 'config/vm.example.json', 'config/win10-tools.lock.json',
        'fixtures/safe/rich_reference/' + RICH_SAMPLE, 'fixtures/safe/rich_reference/LICENSE.md',
        'vm_tools/code_ranker.json', WEIGHTS,
    ))
    return sorted(files, key=lambda p: p.relative_to(root).as_posix())


def source_id(root):
    digest = sha256()
    for file in runtime_files(root):
        digest.update(file.relative_to(root).as_posix().encode() + b'\0')
        digest.update(sha256(file.read_bytes()).digest())
    return 'stealer-win10-' + digest.hexdigest()


def guest_config(root, work):
    config = json.loads((root / 'config/vm.example.json').read_bytes())
    tools = root / 'tools'
    config.update(
        lab_id=source_id(root), show_progress=True, page_chars=2800, max_sample_bytes=32000000,
        sample_dir=str(work / 'samples'), evidence_dir=str(work / 'tool-evidence'),
        diec_database=str(tools / 'die/db'), diec_library_dir=str(tools / 'die'),
        pyinstxtractor=str(tools / 'pyinstxtractor.py'),
        pycdc=str(tools / 'bytecode/pycdc.exe'), pycdas=str(tools / 'bytecode/pycdas.exe'),
        ilspycmd=str(tools / 'ilspy/tools/any/win-x64/ilspycmd.exe'),
    )
    for key, path in [('diec', tools / 'die/diec.exe'), ('floss', tools / 'floss/floss.exe')]:
        config[key] = str(path)
        config[key + '_sha256'] = sha256(path.read_bytes()).hexdigest()
    for key in ('pycdc', 'pycdas', 'pyinstxtractor', 'ilspycmd'):
        if not Path(config[key]).is_file():
            raise FileNotFoundError(key)
    if not Path(config['diec_database']).is_dir():
        raise FileNotFoundError('DIE database')
    return config


def main():
    if os.name != 'nt' or len(sys.argv) != 2:
        raise SystemExit('Run MO-VM.cmd from the private CD inside the Windows VM.')
    from vm_tools.isolation import inspect_isolation
    from vm_tools.server import serve

    work = Path(os.environ['LOCALAPPDATA']) / 'StealerLab'
    cfg = guest_config(ROOT, work)
    print('Win10 VM: VMnet1 host-only, no gateway, clipboard, drag/drop and shared folders OFF.')
    print('Confirm that a clean snapshot exists. Power off other labs using the same IP.')
    if input('Type YES to confirm all conditions: ').strip() != 'YES':
        raise SystemExit('Stopped. Check the isolation settings first.')
    cfg['isolation_attestation'] = dict.fromkeys(cfg['isolation_attestation'], True)
    inspect_isolation(cfg)
    samples = Path(cfg['sample_dir'])
    samples.mkdir(parents=True, exist_ok=True)
    reference = (ROOT / 'fixtures/safe/rich_reference' / RICH_SAMPLE).read_bytes()
    if sha256(reference).hexdigest() != RICH_SHA256:
        raise ValueError('Rich control digest mismatch')
    target = samples / RICH_SAMPLE
    if target.exists():
        if target.is_symlink() or target.read_bytes() != reference:
            raise ValueError('Existing Rich control differs. Inspect the VM directory.')
    else:
        # Windows does not allow unlinking a read-only hard link created by the Linux installer.
        with target.open('xb') as output:
            output.write(reference)
    print('VM data:', work, flush=True)
    return serve(cfg, Path(sys.argv[1]).read_text(encoding='ascii').strip())


if __name__ == '__main__':
    raise SystemExit(main())
