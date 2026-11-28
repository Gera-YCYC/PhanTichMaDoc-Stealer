import hashlib
import json
from pathlib import Path
import pytest

from training.train_ranker import train
from vm_tools.code_search import FEATURES, MODEL_PATH, load_model, select_contexts


@pytest.mark.parametrize("previous, expected, replaced", [
    ([], [1, 22], None), ([1], [1, 22], None),
    ([22], [1, 45], 22), ([1, 22, 45], [1, 22], None),
])
def test_new_second_hit_keeps_primary_and_source_budget(previous, expected, replaced):
    hits = {1, 9, 22, 45}
    lines = [{"line":n, "text":"record(value)" if n in hits else "pass"}
             for n in range(1, 52)]
    rows, groups, count = select_contexts({"lines":lines}, "record", max_contexts=2,
                                          max_chars=512, previous_anchors=previous)
    assert count == len(hits)
    assert [g["anchor_line"] for g in groups] == expected
    assert groups[1].get("replaces_anchor") == replaced
    assert "replaces_anchor" not in groups[0]
    assert set(expected) <= {r["line"] for r in rows}
    assert sum(50 + len(r["text"]) for r in rows) <= 512


def test_frozen_training_reproduces_checkpoint_without_test_updates():
    root=Path(__file__).resolve().parents[1]
    raw=(root/'training/corpus/code-reference-v1.json').read_bytes()
    data=json.loads(raw); model=load_model()
    w,b,history=train(data)
    assert model['dataset_sha256']==hashlib.sha256(raw).hexdigest()
    # Windows CRT and Linux libm may differ at the last floating-point bit.
    assert w==pytest.approx(model['weights'],rel=0,abs=1e-12)
    assert b==pytest.approx(model['bias'],rel=0,abs=1e-12)
    assert history[-1]['train_binary_cross_entropy_plus_l2']<history[0]['train_binary_cross_entropy_plus_l2']
    for row in data['rows']:
        if row['split']!='train': row['label']=1-row['label']
    w2,b2,_=train(data)
    assert (w,b)==(w2,b2)


def test_search_keeps_actual_hit_and_immutable_line_offsets():
    lines=[{'line':i+1,'text':'// filler '+str(i)} for i in range(120)]
    lines[2]['text']='public static void SendData(string value)'
    lines[70]['text']='client.SendData(value);'
    record={'lines':lines}
    selected,groups,count=select_contexts(record,'SendData',load_model(),max_contexts=1,max_chars=500)
    assert count==2 and groups[0]['anchor_line']==71
    assert any(r==lines[70] for r in selected)
    assert all(r==lines[r['line']-1] for r in selected)
    assert sum(len(r['text'])+50 for r in selected)<=500
