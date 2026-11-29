from vm_tools.evidence import EvidenceStore
from stealer_agent.contracts import validate_action
from stealer_agent.bytecode_classes import agree, witness


def test_bytecode_recovery_reads_an_opcode_page_after_a_miss(tmp_path):
    store = EvidenceStore(tmp_path, page_chars=500)
    header = ["entry.pyc (Python 3.12)", "[Names]", "'cache.read()'", "'LOAD_GLOBAL'", "'CALL 1'"]
    source = header + ["'another_name'"] * 12 + [
        "[Disassembly]", "   0 LOAD_GLOBAL   0: print", "  10 LOAD_CONST   1: 'text'", "  12 CALL   1",
    ]
    rec = store.add(sample="example.pyc", sample_sha256="a"*64, tool="disassemble_python",
                    backend="pycdas", text="\n".join(source))
    eid = rec["evidence_id"]
    miss = store.search(eid, "a"*64, "absent-query")
    hint, = miss["navigation_pages"]
    assert hint["page"] > 0 and hint["anchor"] == len(source)
    chosen = store.page(eid, hint["page"])
    assert chosen["navigation_anchor"] == hint["anchor"]
    assert chosen["output_sha256"] == rec["output_sha256"]
    assert any(row["line"] == hint["anchor"] and row["text"] == source[-1] for row in chosen["lines"])


def test_class_witness_checks_body_name_base_offset_and_store():
    listing = ["0 LOAD_BUILD_CLASS", "2 LOAD_CONST 1: <CODE> Child", "4 MAKE_FUNCTION 0",
               "6 LOAD_CONST 2: 'Child'", "8 LOAD_GLOBAL 0: pkg", "10 LOAD_ATTR 0: Parent",
               "12 CALL 3", "20 STORE_NAME 1: Child"]
    ref = {"evidence_id":"entry","line":10,"quote":"\n".join(listing)}
    card = {"tool":"disassemble_python","reference":ref,"focus_lines":[16]}
    source = {"entry":{"line_map":{1:"entry.pyc (Python 3.12)"}}}
    fact=witness(card,source)
    assert fact=={"class_name":"Child","base_name":"pkg.Parent","first":10,"call":16,"last":17}
    assert not agree({"relation":"direct_call","class_name":"Child","base_name":"pkg.Parent"},fact)
    for old,new in [("0 LOAD_BUILD_CLASS","0 PUSH_NULL"),("2: 'Child'","2: 'Other'"),
                    ("STORE_NAME 1: Child","STORE_NAME 1: Other"),("12 CALL 3","2 CALL 3")]:
        ref["quote"]="\n".join(listing).replace(old,new)
        assert witness(card,source) is None


def test_miss_points_to_existing_readable_pages_without_exporting_names(tmp_path):
    store = EvidenceStore(tmp_path,page_chars=125)
    source = ['// fake.DoNotRead()', 'var x = "hidden.InLiteral()";', 'using System;',
              'cache.Store(value);', '}', ' ', 'result = stream.Read(buffer);']
    record = store.add(sample='fixture',sample_sha256='a'*64,tool='decompile_dotnet',backend='test',text='\n'.join(source))
    eid = record['evidence_id']
    miss = store.search(eid,'a'*64,'absent-query')
    assert miss['hit_count']==0 and miss['lines']==[]
    hints = miss['navigation_pages']
    assert hints
    for hint in hints:
        assert set(hint) == {'page','anchor'} and hint['anchor'] in (4,7)
        page = store.page(eid,hint['page'])
        assert hint['anchor'] == page['navigation_anchor']
        assert hint['anchor'] in {r['line'] for r in page['lines']}


def test_occurrence_order_ablation_never_loads_checkpoint(tmp_path,monkeypatch):
    store = EvidenceStore(tmp_path)
    record = store.add(sample='fixture',sample_sha256='a'*64,tool='decompile_dotnet',backend='test',
                       text='// item\n' + '\n'.join(['x=1;']*24) + '\nservice.item();')
    def unexpected():
        raise AssertionError('Baseline must use source order')
    monkeypatch.setattr('vm_tools.evidence.load_model',unexpected)
    args={'sample':'fixture','query':'item','evidence_id':record['evidence_id'],'occurrence_order':True}
    validate_action({'action':'search_evidence','arguments':args,'report':None,'reason':'Check retrieval order'})
    out=store.search(record['evidence_id'],'a'*64,'item',occurrence_order=True)
    assert out['retrieval_model_sha256'] is None and out['search_groups'][0]['anchor_line']==1
