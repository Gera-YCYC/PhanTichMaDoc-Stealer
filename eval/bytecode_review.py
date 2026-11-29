"""Compare what the SLM wrote to identical bytecode excerpts and public upstream source."""
import argparse
import ast
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError

from eval.bytecode_recovery import PUBLIC as NAVIGATION, trace
from eval.release_scan import ROOT
from stealer_agent import bytecode_classes
from stealer_agent.journal import canonical, dump_json, verified_entries

PUBLIC = NAVIGATION.with_name('release-python-bytecode-review.json')
WITNESSED = NAVIGATION.with_name('release-python-class-check.json')
COMMIT = '0bc9ab55dde7020b9c6a9457bdce86b43fddc5d1'
URL = f'https://raw.githubusercontent.com/instaloader/instaloader/{COMMIT}/instaloader/__main__.py'
SOURCE_SHA = 'c12d0c8ebd6907b6843eb4637eb6bc57a8374e627ac0934c38b5826005d51031'


def fetch_source():
    try:
        with urlopen(URL,timeout=12) as response:
            return response.read(1_000_000)
    except (URLError, TimeoutError):
        blob='https://api.github.com/repos/instaloader/instaloader/git/blobs/e76dfea495bd8757ca90ed0c3a189087b556a6cb'
        with urlopen(blob,timeout=20) as response:
            return b64decode(json.load(response)['content'])


def source_facts(data):
    if sha256(data).hexdigest()!=SOURCE_SHA:
        raise ValueError('Different upstream source')
    nodes = list(ast.walk(ast.parse(data)))
    prints = [n.lineno for n in nodes if isinstance(n,ast.Call) and ast.unparse(n.func)=='print'
              and any(isinstance(a,ast.JoinedStr) and any(isinstance(x,ast.Name) and x.id=='username'
                      for x in ast.walk(a)) for a in n.args)]
    has_attribute = [n.lineno for n in nodes if isinstance(n,ast.Call)
                     and ast.unparse(n)=='hasattr(item_type, node.id)']
    classes = {n.name:n.lineno for n in nodes if isinstance(n,ast.ClassDef) and
               (n.name,[ast.unparse(b) for b in n.bases]) in
               [('TransformFilterAst',['ast.NodeTransformer']), ('ExitCode',['IntEnum'])]}
    imports = [n.lineno for block in nodes if isinstance(block,ast.Try) and any(h.type and
               ast.unparse(h.type)=='ImportError' for h in block.handlers) for n in block.body
               if isinstance(n,ast.Import) and any(a.name=='browser_cookie3' for a in n.names)]
    direct = [n.lineno for n in nodes if isinstance(n,ast.Call) and ast.unparse(n.func)=='ast.NodeTransformer']
    return {'print_username_lines':sorted(prints),'hasattr_item_type_node_id':has_attribute,'class_lines':classes,
            'guarded_import_lines':imports,'direct_ast_NodeTransformer_calls':direct}


def arm(run):
    row = trace(run)
    if row['sha256']!='a4c6501fdd725546c2ad41dbbd67784c32e6bf586efa68adf1526fff6e67212d':
        raise ValueError('Only the public clean Instaloader release may be exported here')
    folder = ROOT/'runs'/run
    events = list(verified_entries((folder/'events.jsonl').read_bytes().splitlines()))
    report = events[-1]['result']['analysis']
    accepted = {c['id']:c for c in report['claims']}
    by_id = {}
    cards = {}
    for e in events:
        if e['event']=='model_request' and e['phase']=='card_generate':
            payload = json.loads(e['messages'][-1]['content'])
            if payload['tool']=='disassemble_python':
                cards[payload['card_id']] = {'payload_sha256':sha256(canonical(payload)).hexdigest(),
                    'prompt_sha256':sha256(e['messages'][0]['content'].encode()).hexdigest(), 'claims':[]}
        if e['event']=='card_claim_proposed' and e['card_id'] in cards:
            claim = e['claim']
            if claim['id'] in accepted and accepted[claim['id']]!=claim:
                raise ValueError('Retained text differs from proposal')
            comparison = {'id':claim['id'],'kind':claim['kind'],'text':claim['text'],'retained':claim['id'] in accepted}
            by_id[claim['id']] = comparison
            cards[e['card_id']]['claims'].append(comparison)
        if e['event']=='card_claim_review' and e['claim_id'] in by_id:
            by_id[e['claim_id']]['model_supported'] = e['check']['supported']
    if accepted.keys()-by_id.keys() or any('model_supported' not in c for c in by_id.values()):
        raise ValueError('Unaccounted claims in the bytecode comparison')
    return {'trace':row,'cards':cards}


def verify(data):
    original = json.loads(NAVIGATION.read_bytes())['after']
    before,after = data['original'],data['revised']
    a,b = before['trace'],after['trace']
    if a!=original or a['run']==b['run'] or a['source']==b['source'] or any(
            a[k]!=b[k] for k in ('sha256','bytecode','model','config')):
        raise ValueError('Comparison is not between the two matched clean-file analyses')
    if data['source_sha256']!=SOURCE_SHA or data['source_url']!=URL:
        raise ValueError('Different upstream revision')
    if data['changed_source_files']!=['stealer_agent/evidence_cards.py']:
        raise ValueError('The report instructions must be the only changed agent/VM source file')
    for arm_data in (before,after):
        candidates=[c for card in arm_data['cards'].values() for c in card['claims']]
        if (len({c['id'] for c in candidates})!=len(candidates)
                or sum(c['retained'] for c in candidates)!=arm_data['trace']['claims']):
            raise ValueError('Claim list and final report count disagree')
    return sorted(k for k,card in before['cards'].items() if k in after['cards'] and
                  card['payload_sha256']==after['cards'][k]['payload_sha256'])


def changed_sources(first,after):
    def manifest(run):
        log=ROOT/'runs'/run/'events.jsonl'
        return next(e['files'] for e in verified_entries(log.read_bytes().splitlines()) if e['event']=='source_version')
    a,b=manifest(first),manifest(after)
    return sorted(k for k in a.keys()|b.keys() if a.get(k)!=b.get(k))


def class_checks(run):
    analysis=arm(run)
    events=list(verified_entries((ROOT/'runs'/run/'events.jsonl').read_bytes().splitlines()))
    source={}
    cards={}
    generations={}
    checks=[]
    for e in events:
        if e['event']=='observation' and e['raw']['status']=='ok':
            r=e['model_visible']
            source.setdefault(r['evidence_id'],{'line_map':{}})['line_map'].update(
                {s['line']:s['text'] for s in r['lines']})
        if e['event']=='evidence_cards_selected':
            cards={c['card_id']:c for c in e['cards']}
        if e['event']=='model_request' and e['phase']=='card_generate':
            current=json.loads(e['messages'][-1]['content'])['card_id']
            generations[current]=[e]
        if e['event']=='model_response' and e['phase']=='card_generate':
            generations[current].append(e)
        if e['event']=='bytecode_class_checked':
            card=cards[e['card_id']]
            ref=card['reference']
            rows=source[ref['evidence_id']]['line_map']
            if ref['quote']!='\n'.join(rows[i] for i in range(ref['line'],ref['end_line']+1)):
                raise ValueError('Class excerpt differs from the projected VM rows')
            fact=bytecode_classes.witness(card,source)
            request,reply=generations[e['card_id']]
            if (fact is None or fact!=e['witness'] or ref['evidence_id']!=e['evidence_id']
                    or request['schema']!=bytecode_classes.question(fact)[1] or reply['action']!=e['answer']
                    or bytecode_classes.agree(reply['action'],fact)!=e['confirmed']):
                raise ValueError('VM witness and Qwen relation check differ')
            claims=analysis['cards'][e['card_id']]['claims']
            if (not e['confirmed'] and claims or len(claims)>1 or any(c['kind']!='observation' for c in claims)):
                raise ValueError('A class observation requires agreement with the VM witness')
            checks.append({'card':e['card_id'],'witness':fact,'answer':e['answer'],'confirmed':e['confirmed'],
                           'request':request['sequence'],'reply':reply['sequence'],'event':e['sequence']})
    prior=json.loads(PUBLIC.read_bytes())
    runs=[prior[k]['trace']['run'] for k in ('original','revised')]+[run]
    order={}
    for name in runs:
        log=ROOT/'runs'/name/'events.jsonl'
        lookup={}
        for e in verified_entries(log.read_bytes().splitlines()):
            if e['event']=='model_request' and e['phase']=='card_generate':
                body=json.loads(e['messages'][-1]['content'])
                key=body.pop('card_id')
                digest=sha256(canonical(body)).hexdigest()
                if digest in lookup:
                    raise ValueError('Ambiguous duplicate card content')
                lookup[digest]=key
        order[name]=lookup
    matched=[{'content_sha256':h,'original':order[runs[0]][h],
              'revised':order[runs[1]][h],'final':order[run][h]}
             for h in order[runs[0]] if h in order[runs[1]] and h in order[run]]
    return {'analysis':analysis,'checks':checks,'matched_content':matched}


def verify_final(data,prior):
    original=prior['original']
    final=data['analysis']
    if (any(original['trace'][k]!=final['trace'][k] for k in ('sha256','config','model','bytecode'))
            or final['trace']['source'] in {prior[k]['trace']['source'] for k in ('original','revised')}):
        raise ValueError('Final run has different inputs or unchanged software')
    expected=set()
    for check in data['checks']:
        key=check['card']
        if (key in expected or key not in final['cards'] or not check['request']<check['reply']<check['event']
                or check['confirmed']!=bytecode_classes.agree(check['answer'],check['witness'])):
            raise ValueError('Invalid class check')
        expected.add(key)
    matched=data['matched_content']
    if len({r['content_sha256'] for r in matched})!=len(matched):
        raise ValueError('Ambiguous card pairing')
    for name,cards in [('original',original['cards']),('revised',prior['revised']['cards']),('final',final['cards'])]:
        keys=[p[name] for p in matched]
        if len(set(keys))!=len(keys) or set(keys)-cards.keys():
            raise ValueError('Unknown or duplicate compared card')
    return matched


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--collect',metavar='REVISED_RUN')
    cli.add_argument('--collect-final',metavar='RUN')
    cli.add_argument('--verify-private',action='store_true')
    source=cli.add_mutually_exclusive_group()
    source.add_argument('--source-file',type=Path)
    source.add_argument('--fetch-source',action='store_true')
    args=cli.parse_args()
    facts=None
    if args.source_file:
        facts=source_facts(args.source_file.read_bytes())
    elif args.fetch_source:
        facts=source_facts(fetch_source())
    if args.collect:
        if facts is None:
            cli.error('Collection needs the pinned upstream source')
        first=json.loads(NAVIGATION.read_bytes())['after']['run']
        result={'original':arm(first),'revised':arm(args.collect),'source_url':URL,'source_sha256':SOURCE_SHA,
                'source_facts':facts,'changed_source_files':changed_sources(first,args.collect)}
        verify(result)
        if PUBLIC.exists() and result!=json.loads(PUBLIC.read_bytes()):
            raise ValueError('Published comparison already exists')
        dump_json(PUBLIC,result)
    data=json.loads(PUBLIC.read_bytes())
    identical=verify(data)
    if facts is not None and facts!=data['source_facts']:
        raise ValueError('Upstream syntax differs')
    if args.verify_private and any(arm(data[k]['trace']['run'])!=data[k] for k in ('original','revised')):
        raise ValueError('Private replay differs')
    if args.verify_private and changed_sources(data['original']['trace']['run'],data['revised']['trace']['run'])!=data['changed_source_files']:
        raise ValueError('Agent/VM source difference has changed')
    if args.collect_final:
        final=class_checks(args.collect_final)
        verify_final(final,data)
        if WITNESSED.exists() and final!=json.loads(WITNESSED.read_bytes()):
            raise ValueError('Published class checks already exist')
        dump_json(WITNESSED,final)
    if WITNESSED.is_file() or not args.collect:
        final=json.loads(WITNESSED.read_bytes())
        verify_final(final,data)
        if args.verify_private and final!=class_checks(final['analysis']['trace']['run']):
            raise ValueError('Private class check differs')
    print(json.dumps({'identical_prompt_trial_cards':identical,'prompt_trial_claims':data['revised']['trace']['claims'],
                      'class_checks':len(final['checks']) if WITNESSED.is_file() else None}))
