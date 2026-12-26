"""Build a private pairing CD from a public, reproducible guest package."""
import argparse
import concurrent.futures
import io
import json
from pathlib import Path
import secrets
import tempfile
import zipfile

from scripts.fetch_setup_assets import fetch, sha
from scripts.win10_lab import ROOT, guest_config, runtime_files, source_id


def prepare_files(root, cache, tree, offline):
    items = json.loads((root / 'config/win10-tools.lock.json').read_bytes())['assets']
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        files = list(pool.map(lambda item: fetch(item, cache, offline), items))
    targets = {'python-': 'runtime', 'die_win': 'tools/die', 'floss-': 'tools/floss',
               'ilspycmd.': 'tools/ilspy', 'pycdc-': 'tools/bytecode'}
    for file in files:
        if file.name in ('pyinstxtractor.py', 'pyinstxtractor-LICENSE'):
            (tree / 'tools').mkdir(exist_ok=True)
            (tree / 'tools' / file.name).write_bytes(file.read_bytes())
            continue
        if file.suffix == '.whl':
            dest = 'deps'
        else:
            dest, = [v for k, v in targets.items() if file.name.startswith(k)]
        with zipfile.ZipFile(file) as archive:
            archive.extractall(tree / dest)
    (tree / 'runtime/python311._pth').write_text('python311.zip\n.\n..\n../deps\n', encoding='ascii')
    for path in runtime_files(root):
        out = tree / path.relative_to(root)
        out.parent.mkdir(exist_ok=True, parents=True)
        out.write_bytes(path.read_bytes())
    (tree / 'scripts/__init__.py').touch()
    if guest_config(tree, tree)['lab_id'] != source_id(root):
        raise ValueError('Source changed during ISO preparation')


def write_cd(target, bundle, key, launcher):
    import pycdlib

    disc = pycdlib.PyCdlib()
    disc.new(interchange_level=3, joliet=3, vol_ident='STEALERLAB')
    buffers = []
    for name, data in [('LAB.KEY', key), ('TOOLS.SHA', sha(bundle).encode()), ('MO-VM.CMD', launcher)]:
        stream = io.BytesIO(data)
        buffers.append(stream)
        disc.add_fp(stream, len(data), iso_path='/' + name.replace('-', '_') + ';1', joliet_path='/' + name)
    disc.add_file(str(bundle), iso_path='/TOOLS.ZIP;1', joliet_path='/TOOLS.ZIP')
    try:
        disc.write(str(target))
    finally:
        disc.close()


def build(root, cache, dest, offline=False):
    dest.mkdir(parents=True, exist_ok=True)
    key_file = dest / 'lab.token'
    if not key_file.exists():
        with key_file.open('xb') as output:
            output.write(secrets.token_hex(32).encode())
    key = key_file.read_bytes()
    if len(key) != 64 or not key.isalnum():
        raise ValueError('Invalid pairing key, use a fresh project folder')
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        folder = Path(tmp)
        tree = folder / 'guest'
        tree.mkdir()
        prepare_files(root, cache, tree, offline)
        bundle = folder / 'tools.zip'
        with zipfile.ZipFile(bundle, 'w', zipfile.ZIP_DEFLATED, compresslevel=2) as archive:
            for path in sorted(tree.rglob('*')):
                if path.is_file():
                    archive.write(path, path.relative_to(tree).as_posix())
        image = folder / 'StealerLab-Win10.iso'
        write_cd(image, bundle, key, (root / 'scripts/Run-Guest.cmd').read_bytes())
        image.replace(dest / image.name)
        print('Private VM CD ready:', dest / image.name)
        print('Source ID:', source_id(root))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline', action='store_true')
    args = parser.parse_args()
    build(ROOT, ROOT / 'private/win-assets', ROOT / 'private/win10', args.offline)
