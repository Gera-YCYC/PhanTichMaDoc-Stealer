"""Sync trusted source only through pinned SSH; never copy samples from VM to host."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from stealer_agent.ranker_policy import WEIGHTS, candidate_model
SSH = ['-i', str(ROOT / 'private/lab-vm/admin_ed25519'), '-o', 'BatchMode=yes', '-o',
       'StrictHostKeyChecking=yes', '-o', 'UserKnownHostsFile=' + str(ROOT / 'private/lab-vm/known_hosts')]
DEST = 'labadmin@192.168.56.101'


def runtime_files():
    paths = [p for name in ('stealer_agent', 'vm_tools') for p in (ROOT / name).glob('*.py')]
    paths.extend((ROOT/'vm_tools').glob('code_ranker.json'))
    if (ROOT / WEIGHTS).is_file():
        candidate_model(ROOT)
        paths.append(ROOT / WEIGHTS)
    return paths


def sync():
    paths = runtime_files()
    bundle = ROOT / 'private/lab-vm/source-update.tar'
    manifest = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    with tarfile.open(bundle, 'w') as archive:
        for path in paths:
            archive.add(path, arcname=path.relative_to(ROOT).as_posix())
    receipt = ROOT / 'evidence/local/source-manifest.json'
    receipt.write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    subprocess.run(['scp', *SSH, str(bundle), str(receipt), DEST + ':/home/labadmin/'], check=True)
    command = ('sudo systemctl stop stealer-lab.service && '
               'sudo tar -xf /home/labadmin/source-update.tar -C /opt/stealer-lab && '
               'sudo chown -R root:root /opt/stealer-lab/stealer_agent /opt/stealer-lab/vm_tools && '
               'sudo find /opt/stealer-lab/stealer_agent /opt/stealer-lab/vm_tools -type d -exec chmod 0755 {} + && '
               'sudo find /opt/stealer-lab/stealer_agent /opt/stealer-lab/vm_tools -type f -exec chmod 0644 {} + && '
               'sudo cp /home/labadmin/source-manifest.json /opt/stealer-lab/source-manifest.json && '
               'sudo systemctl start stealer-lab.service')
    subprocess.run(['ssh', *SSH, DEST, command], check=True)
    reference = ROOT / 'fixtures/safe/rich_reference/rich_export_format.py'
    subprocess.run(['ssh', *SSH, DEST, 'cd /opt/stealer-lab && sudo python3 -m vm_tools.install_reference'],
                   input=reference.read_bytes(), check=True, timeout=20)
    print(json.dumps({'source_files': len(paths), 'manifest': str(receipt), 'service_restarted': True}))


if __name__ == '__main__':
    sync()
