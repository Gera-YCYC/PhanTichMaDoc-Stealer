"""Reproduce strict verdict scoring on the two preregistered upstream releases."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
import re

from eval.model_identity import audit
from eval.release_scan import LOCK, ROOT, frozen_plan
from stealer_agent.demo_samples import SOURCE_CONTROL
from stealer_agent.journal import dump_json, verified_entries

PUBLIC = ROOT/'deliverables/real-demo-evidence/release-control-verdicts.json'


def first_runs(plan):
    starts = {sample:[] for sample in plan['samples']}
    for path in (ROOT/'runs').glob('*/events.jsonl'):
        if not re.fullmatch(r'\d{8}T\d{6}_[a-f0-9]{8}',path.parent.name):
            continue
        with path.open('rb') as stream:
            first = stream.readline()
        if first:
            event = json.loads(first)
            if event.get('event')=='run_started' and event.get('sample') in starts:
                starts[event['sample']].append((datetime.fromisoformat(event['timestamp']),path.parent))
    if any(not paths for paths in starts.values()):
        raise ValueError('Missing first attempt for a scheduled release')
    return {sample:min(paths)[1] for sample,paths in starts.items()}


def collect():
    plan = frozen_plan()
    test = plan['verdict_test']
    config_path = ROOT/test['config']
    if sha256(config_path.read_bytes()).hexdigest() != test['config_sha256']:
        raise ValueError('Settings differ from preregistration')
    settings = {k:v for k,v in json.loads(config_path.read_bytes()).items() if 'token' not in k}
    rows = []
    for sample,folder in first_runs(plan).items():
        raw = (folder/'events.jsonl').read_bytes()
        events = list(verified_entries(raw.splitlines()))
        report = json.loads((folder/'report.private.json').read_bytes())
        if events[-1].get('result') != report or events[-1]['event'] != 'run_finished':
            raise ValueError('Missing terminal report for first attempt')
        cfg = events[0]['config']
        digest = plan['samples'][sample]['sha256']
        if cfg != {**settings,'live_progress':True,'neutral_sample_id':True,'require_course_model':True,
                   'evidence_kind':SOURCE_CONTROL,'expected_sample_sha256':digest}:
            raise ValueError('Wrong model settings or registered sample')
        identity = audit(folder.name)
        if (identity['sample'] != sample or identity['model_digest'] != test['model_digest']
                or identity['journal_sha256'] != sha256(raw).hexdigest()):
            raise ValueError('Inconsistent model or journal identity')
        if any(e.get('action') == 'test_yara' for e in events if e['event']=='action_dispatched'):
            raise ValueError('YARA entered the analysis before the verdict')
        errors = []
        for e in events:
            if e['event']=='observation' and e['raw']['status']!='ok':
                errors.append({'step':e['step'],'tool':e['raw']['tool'],'status':e['raw']['status']})
        rows.append({**identity,'claims':len(report['analysis']['claims']),'tools':sorted(report['successful_tools']),
                     'errors':errors,
                     'terminal_sequence':events[-1]['sequence'],
                     'reference_verdict':plan['samples'][sample]['expected_verdict']})
    return {'plan_sha256':sha256(LOCK.read_bytes()).hexdigest(),'rows':rows}


def score(result):
    plan = frozen_plan()
    test = plan['verdict_test']
    rows = result['rows']
    if (result['plan_sha256'] != sha256(LOCK.read_bytes()).hexdigest() or
            [row['sample'] for row in rows] != list(plan['samples']) or
            len({row['run'] for row in rows}) != len(rows) or len({row['source_sha256'] for row in rows}) != 1):
        raise ValueError('Different model cohort or source revision')
    scored = []
    for row in rows:
        entry = plan['samples'][row['sample']]
        if (row['sample_sha256'] != entry['sha256'] or row['reference_verdict'] != entry['expected_verdict']
                or row['model_digest'] != test['model_digest'] or not row['neutral_id'] or row['model_id'] != 'case.bin'
                or any(row['exposure'].values()) or row['observations'] > row['dispatches']
                or row['responses'] > row['requests'] or not re.fullmatch(r'[0-9a-f]{64}', row['journal_sha256'])):
            raise ValueError('Invalid identities, request or observation counts')
        completed = row['status'].startswith('completed')
        scored.append({'product':entry['product'],'branch':entry['branch'],'run':row['run'],'status':row['status'],
                       'expected':entry['expected_verdict'],'verdict':row['verdict'],'correct':completed and row['verdict']==entry['expected_verdict'],
                       'claims':row['claims'],'model_calls':row['responses'],'tool_calls':row['dispatches'],
                       'tool_errors':row['tool_errors'],'seconds':row['seconds']})
    return {'rows':scored,'attempts':len(rows),'correct':sum(r['correct'] for r in scored)}


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--collect',action='store_true')
    cli.add_argument('--verify-private',action='store_true')
    args = cli.parse_args()
    if args.collect:
        observed = collect()
        score(observed)
        if PUBLIC.exists() and json.loads(PUBLIC.read_bytes()) != observed:
            raise ValueError('Already published a different observation')
        dump_json(PUBLIC,observed)
    result = json.loads(PUBLIC.read_bytes())
    if args.verify_private and collect() != result:
        raise ValueError('Private journals differ from published observations')
    print(json.dumps(score(result),indent=2))
