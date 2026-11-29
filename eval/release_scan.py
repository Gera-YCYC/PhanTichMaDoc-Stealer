"""Score the frozen rules on the release-control cohort. No model or sample required."""
from hashlib import sha256
import json
import re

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


if __name__ == '__main__':
    print(json.dumps(score(read(PUBLIC)),indent=2))
