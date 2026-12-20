"""Fixed entry point for bounded source parsing inside the analysis VM."""
import json
from pathlib import Path
import sys
from .syntax_context import related_contexts
from .operation_facts import extract_operations
from .operation_selection import PRIMARY_LIMIT, archive_operations, select_operations

if len(sys.argv) != 2:
    raise SystemExit('Expected one trusted snapshot path')
path = Path(sys.argv[1])
if not path.is_absolute() or path.stat().st_size > 5_000_000:
    raise SystemExit('Invalid context snapshot')
request = json.loads(path.read_text(encoding='utf-8'))
result = related_contexts(request['record'], request['anchors'])
try:
    operations = extract_operations(request['record'], extra_links=8 if request['record']['tool'] == 'decompile_dotnet' else 0)
    visible = set(request.get('visible_lines', request['anchors']))
    chosen, rows = select_operations(
        request['record'], operations['facts'], request['anchors'], visible, result
    )
    rows.update({r['line']:r for r in result['lines']})
    result.update(lines=[rows[n] for n in sorted(rows)], operation_facts=chosen,
                  operation_backend=operations['backend'])
except Exception as exc:
    result['operation_facts'] = []
    result['operation_status'] = {'status':'unavailable','error_class':type(exc).__name__}
else:
    if request.get('verify_row_use'):
        from .row_use import find_witness as row_use
        try:
            proof = row_use(request['record'], operations['facts'], visible)
            if proof:
                for lo, hi in proof['ranges']:
                    for n in range(lo, hi + 1):
                        rows[n] = request['record']['lines'][n-1]
                result.update(lines=[rows[n] for n in sorted(rows)], row_use=proof)
        except (KeyError, ValueError, TypeError, SyntaxError, RecursionError):
            result['row_use_status'] = 'unavailable'
    if request.get('verify_result_at'):
        from .result_flow import find_witness as result_flow
        try:
            proof = result_flow(request['record'], operations['facts'], visible, request['verify_result_at'])
            if proof:
                numbers = {n for a,b in proof['ranges'] for n in range(a,b+1)}
                numbers.update(n for c in proof['calls'] for n in (c['definition'], c['call']))
                rows.update({n: request['record']['lines'][n-1] for n in numbers})
                result.update(lines=[rows[n] for n in sorted(rows)], result_flow=proof)
        except (KeyError, ValueError, TypeError, SyntaxError, RecursionError):
            result['result_flow_status'] = 'unavailable'
    from .archive_link import find_witness
    try:
        witness=find_witness(request['record'],operations['facts'],visible)
        if witness:
            for role in witness['roles']:
                n=role['line']
                rows[n]=request['record']['lines'][n-1]
            result.update(lines=[rows[n] for n in sorted(rows)], archive_link=witness)
            chosen.extend(archive_operations(
                request["record"], operations["facts"], chosen, visible | rows.keys(), witness
            ))
    except (KeyError, ValueError, TypeError, SyntaxError, RecursionError):
        result['archive_link_status']='unavailable'
    if request.get('verify_staging'):
        from .staging_link import find_witness as staging_path
        try:
            proof = staging_path(request['record'], operations['facts'], visible)
            if proof:
                for n in proof['lines']:
                    rows[n] = request['record']['lines'][n-1]
                result.update(lines=[rows[n] for n in sorted(rows)], staging_link=proof)
        except (KeyError, ValueError, TypeError, SyntaxError, RecursionError):
            result['staging_status'] = 'unavailable'
# Honor the worker's transport bound even with long operation metadata.
payload = json.dumps(result, ensure_ascii=False)
while len(result.get("operation_facts", [])) > PRIMARY_LIMIT and len(payload.encode("utf-8")) >= 100_000:
    result["operation_facts"].pop()
    payload = json.dumps(result, ensure_ascii=False)
print(payload)
