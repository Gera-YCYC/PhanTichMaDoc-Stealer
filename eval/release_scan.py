"""Score the frozen rules on the release-control cohort. No model or sample required."""
from hashlib import sha256
import json
import re
import argparse
from stealer_agent.journal import canonical, verified_entries

from stealer_agent.yara_case import ROOT, RULES, frozen_rule, read, validate_single

LOCK = ROOT/'eval/corpora/release-controls-v1.json'
PUBLIC = ROOT/'deliverables/real-demo-evidence/release-control-scans.json'


def frozen_plan():
    plan = read(LOCK)
    prior = read(ROOT/'eval/corpora/real-yara-development-v3.json')['corpora']
    seen = {r['sha256'] for part in prior.values() for r in part}
    if plan['rules'].keys() != RULES.keys() or len(plan['samples']) != 2:
        raise ValueError('Changed challenge scope')
    for name, entry in plan['samples'].items():
        digest = entry['sha256']
        if (not re.fullmatch(r'[0-9a-f]{64}',digest) or name != 'ref_'+digest[:16]+'.bin'
                or digest in seen or entry['expected_verdict'] != 'benign'):
            raise ValueError('Changed or previously seen release control')
        seen.add(digest)
    for tag,expected in plan['rules'].items():
        if sha256(frozen_rule(tag)[0].encode()).hexdigest() != expected:
            raise ValueError('Changed rules since the challenge was planned')
    return plan


def score(result):
    plan = frozen_plan()
    if (result['plan_sha256'] != sha256(LOCK.read_bytes()).hexdigest()
            or [r['sample'] for r in result['rows']] != list(plan['samples'])
            or not re.fullmatch(r'[0-9a-f]{64}',result['journal_sha256'])):
        raise ValueError('Different evaluation cohort or journal identity')
    scores = {tag:{'negatives':0, 'false_positives':0, 'positives':0, 'tpr':None} for tag in RULES}
    for row in result['rows']:
        sample = row['sample']
        entry = plan['samples'][sample]
        if (row['sha256'] != entry['sha256'] or row['scans'].keys() != scores.keys()
                or row['is_dotnet'] is not (entry['branch'] == '.NET')
                or row['pyinstaller_cookie_present'] is not (entry['branch'] == 'PyInstaller')):
            raise ValueError('VM format or sample differs from the preregistered release')
        for tag, arm in row['scans'].items():
            digest = plan['rules'][tag]
            if (arm['generation'] != RULES[tag][0] or arm['rule_sha256'] != digest
                    or arm['scan'] != arm['repeat']):
                raise ValueError('Changed generation, rule or repeat scan')
            hit = validate_single(arm['scan'],sample,row['sha256'],digest)
            scores[tag]['false_positives'] += int(hit['matched'])
            scores[tag]['negatives'] += 1
    for counts in scores.values():
        counts['fpr'] = counts['false_positives']/counts['negatives']
    return scores


def verify_private(result):
    """Reconstruct reported observations from original VM output, including their line hashes."""
    if not re.fullmatch(r'release_scan_[0-9a-f]{12}',result['run']):
        raise ValueError('Invalid release scan identifier')
    raw = (ROOT/'runs'/result['run']/'events.jsonl').read_bytes()
    events = list(verified_entries(raw.splitlines()))
    if (sha256(raw).hexdigest() != result['journal_sha256'] or len(events) != result['journal_events']
            or events[0]['event'] != 'plan' or events[0]['plan_sha256'] != result['plan_sha256']
            or events[0]['rules'] != frozen_plan()['rules'] or events[-1]['event'] != 'finished'
            or events[-1]['rows'] != result['rows']):
        raise ValueError('Challenge journal differs from receipt')
    groups = []
    for e in events[1:-1]:
        if e['event'] in ('identify','scan'):
            groups.append([e['raw']])
        elif e['event'] == 'evidence_page':
            groups[-1].append(e['raw'])
        else:
            raise ValueError('Unexpected challenge event')
    expected = []
    for row in result['rows']:
        expected.append((row,'identify',None))
        for arm in row['scans'].values():
            expected.extend((row,'test_yara',arm[key]) for key in ('scan','repeat'))
    used = set()
    for pages,(row,tool,answer) in zip(groups,expected,strict=True):
        first = pages[0]
        eid = first['evidence_id']
        if eid in used or any((p['sample'],p['sample_sha256'],p['tool'],p['status'],p['evidence_id']) !=
                              (row['sample'],row['sha256'],tool,'ok',eid) for p in pages):
            raise ValueError('Unexpected or repeated VM observation')
        used.add(eid)
        lines = [line for p in pages for line in p['lines']]
        digest = sha256(canonical(lines)).hexdigest()
        if (any(p['output_sha256'] != digest for p in pages)
                or [l['line'] for l in lines] != list(range(1,first['total_lines']+1))):
            raise ValueError('Lines differ from original tool output')
        obj = json.loads(''.join(l['text'] for l in lines))
        if answer is not None:
            if obj != answer:
                raise ValueError('Receipt differs from YARA output')
        elif (row['identifier_output'],row['is_dotnet'],row['pyinstaller_cookie_present'],row['sha256']) != (
                digest,obj['is_dotnet'],obj.get('pyinstaller_cookie_present',False),obj['sha256']):
            raise ValueError('Receipt differs from PE inspection')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--verify-private',action='store_true')
    args = cli.parse_args()
    receipt = read(PUBLIC)
    if args.verify_private:
        verify_private(receipt)
    print(json.dumps(score(receipt),indent=2))
