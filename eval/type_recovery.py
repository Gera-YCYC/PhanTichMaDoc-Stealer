"""Verify class selection and evidence binding after an oversized ILSpy result."""
import argparse
from hashlib import sha256
import json
import re

from eval.model_identity import audit
from eval.release_scan import ROOT
from eval.release_verdict import PUBLIC as FIRST
from scripts.report_experiment_receipt import additional_measurements
from stealer_agent.journal import canonical, dump_json, verified_entries

PUBLIC = ROOT/'deliverables/real-demo-evidence/release-dotnet-recovery.json'


def collect(run, scan_digest=None):
    identity = audit(run)
    folder = ROOT/'runs'/run
    events = list(verified_entries((folder/'events.jsonl').read_bytes().splitlines()))
    terminal = json.loads((folder/'report.private.json').read_bytes())
    if events[-1].get('result') != terminal:
        raise ValueError('Different terminal report')
    catalog, = [e for e in events if e['event']=='dotnet_catalog_available']
    typed, = [e for e in events if e['event']=='dotnet_type_read']
    if not catalog['step'] < typed['step']:
        raise ValueError('Type selected before retrieving catalogue')
    def at(kind,step):
        e, = [e for e in events if e['event']==kind and e.get('step')==step]
        return e
    observed = at('observation',catalog['step'])
    orig = observed['raw']
    rows = observed['model_visible']['lines']
    options = [r['text'] for r in rows if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.+`]{0,149}',r['text'])]
    if (not orig.get('type_catalog') or orig['status']!='error' or orig['tool']!='decompile_dotnet'
            or orig['evidence_id']!=catalog['evidence_id'] or orig['output_sha256']!=catalog['output_sha256']
            or orig['sample_sha256']!=identity['sample_sha256'] or catalog['choices']!=len(options)
            or sha256(canonical(orig['lines'])).hexdigest()!=orig['output_sha256']):
        raise ValueError('Catalog does not reproduce the VM observation')
    step = typed['step']
    req,reply,call,obs = (at(kind,step) for kind in ('model_request','model_response','action_dispatched','observation'))
    branch, = [b['properties'] for b in req['schema']['anyOf'] if b['properties']['action'].get('const')=='decompile_dotnet']
    chosen = typed['type_name']
    result = obs['raw']
    if (options != branch['arguments']['properties']['type_name']['enum'] or chosen not in options
            or reply['action']['arguments'].get('type_name') != chosen or call['arguments'].get('type_name')!=chosen
            or call['action']!='decompile_dotnet' or result['status']!='ok' or result['tool']!=call['action']
            or result['sample_sha256']!=identity['sample_sha256'] or result['output_sha256']!=typed['output_sha256']
            or result['evidence_id']!=typed['evidence_id'] or terminal.get('dotnet_scope')!={'kind':'selected_type','type_name':chosen}):
        raise ValueError('Selected type, schema, VM result or terminal scope differs')
    scans = additional_measurements(folder,terminal,identity['journal_sha256']).get('subsequent_vm_yara_scans',[])
    attachments = [r for r in scans if r['partition']=='sample' and
                   (scan_digest is None or r['scan_journal_sha256']==scan_digest)]
    if len(attachments) != 1:
        raise ValueError('Expected one identified single-file scan attached to the report')
    return {'run':run,'sample_sha256':identity['sample_sha256'],'model_digest':identity['model_digest'],
            'source_sha256':identity['source_sha256'],'config_sha256':identity['other_config_sha256'],
            'journal_sha256':identity['journal_sha256'],'status':identity['status'],'verdict':identity['verdict'],
            'claims':len(terminal['analysis']['claims']), 'calls':identity['responses'],'tools':identity['dispatches'],
            'seconds':identity['seconds'],'type_name':chosen,'choices':len(options),'output_lines':result['total_lines'],
            'tool_errors':terminal['metrics']['tool_errors'],'rejected_claims':len(terminal['analysis']['rejected_claims']),
            'catalog_output':catalog['output_sha256'],'typed_output':result['output_sha256'],
            'catalog_sequence':observed['sequence'],'request_sequence':req['sequence'],'request_sha256':req['messages_sha256'],
            'response_sequence':reply['sequence'],'vm_call_sequence':call['sequence'],'vm_observation_sequence':obs['sequence'],
            'scan':attachments[0]}


def verify(data):
    first, = [r for r in json.loads(FIRST.read_bytes())['rows'] if r['sample_sha256']==data['sample_sha256']]
    seq = [data[k] for k in ('catalog_sequence','request_sequence','response_sequence','vm_call_sequence','vm_observation_sequence')]
    if (data['run']==first['run'] or data['model_digest']!=first['model_digest']
            or data['config_sha256']!=first['other_config_sha256'] or data['source_sha256']==first['source_sha256']
            or not 1<=data['choices']<=16 or not 1<=data['output_lines']<=16000 or sorted(set(seq))!=seq
            or data['scan']['partition']!='sample' or data['scan']['partition_size']!=1):
        raise ValueError('Unexpected comparison or class recovery evidence')
    return data


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--collect',metavar='RUN')
    cli.add_argument('--verify-private',action='store_true')
    args = cli.parse_args()
    if args.collect:
        previous = json.loads(PUBLIC.read_bytes()) if PUBLIC.exists() else None
        result = verify(collect(args.collect, previous['scan']['scan_journal_sha256'] if previous else None))
        if PUBLIC.exists() and json.loads(PUBLIC.read_bytes())!=result:
            raise ValueError('Previous public result already exists')
        dump_json(PUBLIC,result)
    result = verify(json.loads(PUBLIC.read_bytes()))
    if args.verify_private and result!=collect(result['run'], result['scan']['scan_journal_sha256']):
        raise ValueError('Private replay differs')
    print(json.dumps({k:result[k] for k in ('run','type_name','output_lines','status','verdict','claims')}))
