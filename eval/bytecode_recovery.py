"""Trace a clean release from missed searches through page reads to model authoring."""
import argparse
import json
import re

from eval.model_identity import audit
from eval.release_scan import ROOT
from eval.release_verdict import PUBLIC as FIRST
from stealer_agent.journal import dump_json, verified_entries

PUBLIC = ROOT / 'deliverables/real-demo-evidence/release-python-bytecode.json'
CALL = re.compile(r'^\s*\d+\s+(?:CALL|CALL_KW|CALL_METHOD|CALL_FUNCTION(?:_KW|_EX)?)\b')


def trace(run):
    identity = audit(run)
    folder = ROOT / 'runs' / run
    events = list(verified_entries((folder / 'events.jsonl').read_bytes().splitlines()))
    terminal = json.loads((folder / 'report.private.json').read_bytes())
    if events[-1]['event'] != 'run_finished' or events[-1]['result'] != terminal:
        raise ValueError('Terminal report differs from the journal')
    if not identity['neutral_id'] or any(identity['exposure'].values()):
        raise ValueError('Expected a neutral model input')
    steps = {e['step']:e for e in events if e['event']=='action_dispatched'}
    requests = {(e['phase'],e['step']):e for e in events if e['event']=='model_request'}
    replies = {(e['phase'],e['step']):e for e in events if e['event']=='model_response'}
    observations = [e for e in events if e['event']=='observation']
    disasm, = [e['raw'] for e in observations if steps[e['step']]['action']=='disassemble_python']
    eid = disasm['evidence_id']
    if disasm['status'] != 'ok' or disasm['sample_sha256'] != identity['sample_sha256']:
        raise ValueError('Expected the verified VM disassembly of this file')
    hints, seen, reads, misses = {}, {}, [], 0
    for e in observations:
        raw, visible = e['raw'], e['model_visible']
        if raw['evidence_id'] != eid:
            continue
        if raw['output_sha256'] != disasm['output_sha256'] or raw['status'] != 'ok':
            raise ValueError('Unexpected change of disassembly')
        step = e['step']
        call = steps[step]
        raw_lines = {r['line']:r['text'] for r in raw['lines']}
        for line in visible['lines']:
            if raw_lines.get(line['line']) == line['text']:
                seen[line['line']] = line['text']
        if call['action']=='search_evidence' and raw['hit_count']==0:
            misses += 1
            for h in visible.get('navigation_pages',[]):
                if h not in raw.get('navigation_pages',[]):
                    raise ValueError('Offered page differs from VM result')
                hints[h['page']] = h['anchor']
        if call['action']=='read_evidence' and 'navigation_anchor' in raw:
            page, anchor = raw['page'], raw['navigation_anchor']
            req, reply = requests['react',step], replies['react',step]
            options, = [b['properties']['arguments']['properties']['page']['enum']
                        for b in req['schema']['anyOf'] if b['properties']['action'].get('const')=='read_evidence'
                        and b['properties']['arguments']['properties']['evidence_id']=={'const':eid}]
            for args in (call['arguments'], reply['action']['arguments']):
                if (args['page'],args['evidence_id']) != (page,eid):
                    raise ValueError('Selected page differs from dispatch')
            if (hints.get(page)!=anchor or page not in options or reply['action']['action']!='read_evidence'
                    or not CALL.match(seen.get(anchor,'')) or raw_lines.get(anchor)!=seen[anchor]
                    or not req['sequence'] < reply['sequence'] < call['sequence'] < e['sequence']):
                raise ValueError('Unbound navigation anchor')
            reads.append({'page':page,'anchor':anchor,'choices':len(set(options)), 'request':req['sequence'],
                          'response':reply['sequence'],'dispatch':call['sequence'],'observation':e['sequence']})
    writing = []
    for (phase,step),req in requests.items():
        if phase!='card_generate':
            continue
        body = json.loads(req['messages'][-1]['content'])
        if body['tool']!='disassemble_python':
            continue
        sent = set(body['code'].splitlines())
        call_lines = []
        for ref in req['evidence']:
            if ref['evidence_id']!=eid:
                raise ValueError('Writing request uses another bytecode source')
            for r in ref['lines']:
                n,s = r['line'],r['text']
                if CALL.match(s):
                    if seen.get(n)!=s or f'{n} | {s}' not in sent:
                        raise ValueError('Opcode absent from the actual VM rows or outgoing message')
                    call_lines.append(n)
        reply = replies[phase,step]
        writing.append({'card':body['card_id'],'request':req['sequence'],'response':reply['sequence'],
                        'messages_sha256':req['messages_sha256'],'call_lines':sorted(set(call_lines))})
    return {'run':run,'sha256':identity['sample_sha256'],'model':identity['model_digest'],
            'config':identity['other_config_sha256'],'source':identity['source_sha256'],'journal':identity['journal_sha256'],
            'bytecode':disasm['output_sha256'],'lines':disasm['total_lines'],'pages':disasm['page_count'],
            'misses':misses,'offered_pages':sorted(hints),'reads':reads,'writing':writing,
            'model_calls':identity['responses'],'tool_calls':identity['dispatches'],'tool_errors':identity['tool_errors'],
            'seconds':identity['seconds'],'claims':len(terminal['analysis']['claims']),
            'rejected':len(terminal['analysis']['rejected_claims']),'status':identity['status'],'verdict':identity['verdict']}


def compare(data):
    before, after = data['first'], data['after']
    original, = [r for r in json.loads(FIRST.read_bytes())['rows'] if r['sample_sha256']==before['sha256']]
    if ((original['run'],original['journal_sha256']) != (before['run'],before['journal'])
            or original['model_digest']!=before['model'] or original['other_config_sha256']!=before['config']
            or original['source_sha256']!=before['source'] or original['claims']!=before['claims']
            or original['verdict']!=before['verdict']
            or before['run']==after['run'] or before['source']==after['source']
            or any(before[k]!=after[k] for k in ('sha256','model','config','bytecode','lines','pages'))):
        raise ValueError('Comparison differs in file, model, settings or disassembly')
    for row in (before,after):
        authored = {n for card in row['writing'] for n in card['call_lines']}
        for r in row['reads']:
            if (not 1<=r['anchor']<=row['lines'] or r['page'] not in row['offered_pages']
                    or not 0<=r['page']<row['pages'] or r['choices']<1
                    or not r['request']<r['response']<r['dispatch']<r['observation']):
                raise ValueError('Invalid read coordinates')
        if any(not 1<=n<=row['lines'] for n in authored):
            raise ValueError('Invalid writing coordinates')
    return data


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--collect',nargs=2,metavar=('FIRST','AFTER'))
    cli.add_argument('--verify-private',action='store_true')
    args=cli.parse_args()
    if args.collect:
        result = compare(dict(zip(('first','after'), map(trace,args.collect))))
        if PUBLIC.exists() and json.loads(PUBLIC.read_bytes())!=result:
            raise ValueError('Published comparison already exists')
        dump_json(PUBLIC,result)
    data=compare(json.loads(PUBLIC.read_bytes()))
    for arm,row in data.items():
        if args.verify_private and trace(row['run'])!=row:
            raise ValueError('Private journal differs from the published comparison')
        print(arm,row['run'],len(row['reads']),len(row['writing']),row['claims'],row['verdict'])
