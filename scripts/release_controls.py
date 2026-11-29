"""Prepare the two pinned upstream releases, or scan them inside the running VM."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile
import urllib.request
from uuid import uuid4
from zipfile import ZipFile

from sync_vm import DEST, ROOT, SSH
sys.path.insert(0, str(ROOT))
from eval.release_scan import LOCK, PUBLIC, frozen_plan, score
from stealer_agent.journal import Journal, dump_json, verify_journal
from stealer_agent.transport import ToolClient
from stealer_agent.yara_case import frozen_rule, validate_single
from stealer_agent.yara_corpus import read_json_evidence


def release_bytes(entry):
    cache = ROOT/'private/clean-challenge'
    cache.mkdir(parents=True, exist_ok=True)
    path = cache/entry['local_cache']
    expected = entry.get('archive_sha256',entry['sha256'])
    if not path.exists():
        with NamedTemporaryFile(dir=cache, delete=False) as f:
            tmp = Path(f.name)
        try:
            urllib.request.urlretrieve(entry['source'], tmp)
            if sha256(tmp.read_bytes()).hexdigest() != expected:
                raise ValueError('Downloaded release digest differs')
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    if sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError('Cached release digest differs')
    if 'member' in entry:
        with ZipFile(path) as archive:
            member = archive.getinfo(entry['member'])
            if member.file_size != entry['size_bytes']:
                raise ValueError('Unexpected release member size')
            data = archive.read(member)
    else:
        data = path.read_bytes()
        command = ("$ErrorActionPreference='Stop'; $s=Get-AuthenticodeSignature -LiteralPath $env:STEALER_CONTROL_FILE; "
                   "@{status=[string]$s.Status;subject=$s.SignerCertificate.Subject;"
                   "thumb=$s.SignerCertificate.Thumbprint}|ConvertTo-Json -Compress")
        # Windows PowerShell must resolve its own modules when launched from PowerShell 7.
        env = {k:v for k,v in os.environ.items() if k.upper() != 'PSMODULEPATH'}
        signature = json.loads(subprocess.check_output(['powershell.exe','-NoProfile','-Command',command],
            env={**env,'STEALER_CONTROL_FILE':str(path)}, timeout=60))
        if (signature['status'],signature['subject'],signature['thumb']) != (
                'Valid',entry['signature_subject'],entry['signature_thumbprint']):
            raise ValueError('NuGet signature did not verify on this Windows host')
    if len(data) != entry['size_bytes'] or sha256(data).hexdigest() != entry['sha256']:
        raise ValueError('Release binary identity differs')
    return data


def prepare(plan):
    for name, e in plan['samples'].items():
        data = release_bytes(e)
        cmd = 'cd /opt/stealer-lab && sudo python3 -m vm_tools.install_reference ' + e['sha256']
        subprocess.run(['ssh', *SSH, DEST, cmd], input=data, check=True, timeout=80)
        print(name, len(data), flush=True)


def collect(plan):
    cfg = json.loads((ROOT/'config/host.web.example.json').read_bytes())
    vm = ToolClient(cfg, (ROOT/'config/lab.token').read_text(encoding='utf-8-sig').strip())
    if not vm.inspect()['tools']['test_yara'].get('single_file'):
        raise ValueError('Sync the VM tools before scanning')
    journal = Journal(ROOT/'runs'/('release_scan_'+uuid4().hex[:12]))
    plan_hash = sha256(LOCK.read_bytes()).hexdigest()
    journal.append('plan',plan_sha256=plan_hash,rules=plan['rules'])
    rows = []
    for sample, entry in plan['samples'].items():
        obs = vm.call('identify', {'sample':sample})
        if obs['status'] != 'ok' or obs['sample_sha256'] != entry['sha256'] or obs['sample'] != sample:
            raise ValueError('VM sample identity differs')
        journal.append('identify', raw=obs)
        identity = read_json_evidence(vm,obs,journal)
        row = {'sample':sample, 'sha256':entry['sha256'], 'is_dotnet':identity['is_dotnet'],
               'pyinstaller_cookie_present':identity.get('pyinstaller_cookie_present',False),
               'identifier_output':obs['output_sha256'], 'scans':{}}
        for tag, rule_sha in plan['rules'].items():
            rule, generation, _ = frozen_rule(tag)
            scans = []
            for _ in range(2):
                obs = vm.call('test_yara', {'sample':sample,'rule':rule,'corpus':'sample'})
                journal.append('scan',raw=obs)
                if (obs['tool'],obs['status'],obs['sample'],obs['sample_sha256']) != (
                        'test_yara','ok',sample,entry['sha256']):
                    raise ValueError('VM scan belongs to another file or failed')
                scan = read_json_evidence(vm,obs,journal)
                validate_single(scan,sample,entry['sha256'],rule_sha)
                scans.append(scan)
            if scans[0] != scans[1]:
                raise ValueError('Independent VM compilations disagree')
            row['scans'][tag] = {'generation':generation['run_id'], 'rule_sha256':rule_sha,
                                 'scan':scans[0], 'repeat':scans[1]}
        rows.append(row)
    journal.append('finished', rows=rows)
    result = {'run':journal.directory.name,'plan_sha256':plan_hash,'rows':rows,
              'journal_events':verify_journal(journal.path),'journal_sha256':sha256(journal.path.read_bytes()).hexdigest()}
    print(json.dumps(score(result),ensure_ascii=False))
    dump_json(journal.directory/'receipt.json', result)
    # The first completed challenge remains the published observation on subsequent replays.
    try:
        os.link(journal.directory/'receipt.json', PUBLIC)
    except FileExistsError:
        if score(json.loads(PUBLIC.read_bytes())) != score(result):
            raise ValueError('This rerun differs from the first challenge. Retained both receipts.')
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['prepare','scan'])
    args = cli.parse_args()
    plan = frozen_plan()
    if args.action == 'prepare':
        prepare(plan)
    else:
        collect(plan)
