"""Evidence navigation only: structural features never determine maliciousness.

The optional learned ranker is trained on code-reference relevance, not verdicts.
All returned offsets still point into the immutable tool output.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re

FEATURES = ('query_in_code', 'query_in_literal', 'call_on_line', 'assignment_on_line',
            'opcode_use', 'opcode_import', 'table_entry', 'declaration', 'comment',
            'calls_nearby', 'opcodes_nearby', 'query_count_nearby', 'import_context')
VERSION = 'code-reference-features/1'
MODEL_PATH = Path(__file__).with_name('code_ranker.json')
_STRING = re.compile(r'@?"(?:""|\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')
_CALL = re.compile(r'\b[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*\s*\(')
_OPCODE = re.compile(r'^\s*\d+\s+(?:[A-Z][A-Z_0-9]+)\b')
_USE = re.compile(r'^\s*\d+\s+(?:LOAD_(?:GLOBAL|NAME|ATTR|METHOD)|STORE_(?:NAME|GLOBAL|ATTR))\b')
_IMPORT = re.compile(r'^\s*\d+\s+IMPORT_(?:NAME|FROM)\b')
_DECL = re.compile(r'^\s*(?:(?:public|private|protected|internal|static|override|virtual|sealed|async)\s+)+.*\(')


def structural_features(lines, index, query):
    text = lines[index]['text']
    folded = query.casefold()
    code = _STRING.sub('""', text).split('//', 1)[0]
    context = lines[max(0, index-3):index+7]
    declaration = bool(_DECL.search(text) or re.match(r'^\s*(?:def|class)\s', text))
    opcode = bool(_OPCODE.search(text))
    # pycdas tables use a numeric index and a quoted value, without an opcode.
    table = not opcode and bool(re.match(r'^\s*(?:\d+\s*[: ]\s*)?[\'"<]', text))
    return [float(v) for v in (
        folded in code.casefold(), folded in text.casefold() and folded not in code.casefold(),
        bool(_CALL.search(code)) and not declaration, bool(re.search(r'(?<![=!<>])=(?!=)', code)),
        bool(_USE.search(text)), bool(_IMPORT.search(text)), table, declaration,
        text.lstrip().startswith(('//', '#', '/*', '*')),
        min(5, sum(bool(_CALL.search(_STRING.sub('""', row['text']))) for row in context))/5,
        min(5, sum(bool(_OPCODE.search(row['text'])) for row in context))/5,
        min(5, sum(folded in row['text'].casefold() for row in context))/5,
        any(_IMPORT.search(row['text']) for row in lines[max(0,index-3):index+1]),
    )]


def candidates(record, query):
    return [{'index': i, 'line': row['line'], 'features': structural_features(record['lines'], i, query)}
            for i, row in enumerate(record['lines']) if query.casefold() in row['text'].casefold()]


def load_model():
    if not MODEL_PATH.is_file():
        return None
    raw = MODEL_PATH.read_bytes()
    model = json.loads(raw)
    if model.get('feature_version') != VERSION or model.get('features') != list(FEATURES):
        raise ValueError('Retrieval model feature contract mismatch')
    if len(model.get('weights', [])) != len(FEATURES) or any(
            not isinstance(n, (float, int)) or not math.isfinite(n)
            for n in [model.get('bias'), *model.get('weights', [])]):
        raise ValueError('Invalid retrieval model coefficients')
    return {**model, 'sha256': hashlib.sha256(raw).hexdigest()}


def rank(record, query, model=None):
    rows = candidates(record, query)
    if model is None:
        return rows
    for row in rows:
        score = model['bias'] + sum(w*x for w, x in zip(model['weights'], row['features']))
        row['score'] = round(1/(1+math.exp(-max(-40, min(40, score)))), 6)
    return sorted(rows, key=lambda row: (-row['score'], row['line']))


_INSTRUCTION = re.compile(r'^\s*\d+\s+([A-Z][A-Z_0-9]+)\b')
_CALL_OPS = {'CALL', 'CALL_KW', 'CALL_METHOD', 'CALL_FUNCTION', 'CALL_FUNCTION_KW', 'CALL_FUNCTION_EX'}


def bytecode_page(page):
    """Find a CALL instruction with nearby operand loads within the same listing page."""
    preceding = []
    best, best_score = None, -1
    for row in page:
        instruction = _INSTRUCTION.match(row['text'])
        if not instruction:
            preceding.clear()
            continue
        opcode = instruction[1]
        if opcode in _CALL_OPS:
            loads = {op for op in preceding if op.startswith('LOAD_')}
            if loads and len(loads) > best_score:
                best, best_score = (row['line'], loads), len(loads)
            preceding.clear()
        else:
            preceding.append(opcode)
            preceding = preceding[-10:]
    return best


def navigation_pages(pages, limit=8, *, bytecode=False):
    """Find readable call sites on diverse pages. Only page/line numbers leave the VM."""
    ranked = []
    for index, page in enumerate(pages):
        if index > 1000:  # Largest page index accepted by the tool contract.
            break
        if bytecode:
            candidate = bytecode_page(page)
            if candidate:
                anchor, loads = candidate
                ranked.append((index, anchor, loads))
            continue
        names = set()
        anchor = None
        best = 0
        for row in page:
            code = _STRING.sub('""', row['text']).split('//', 1)[0].split('#', 1)[0]
            if _DECL.search(code) or code.lstrip().startswith(('def ', 'class ', '/*', '*')):
                continue
            calls = set(re.findall(r'\.([A-Za-z_]\w{1,79})\s*\(', code))
            if calls:
                names.update(calls)
                if len(calls) > best:
                    anchor, best = row['line'], len(calls)
        if anchor is not None:
            ranked.append((index, anchor, names))
    selected, seen = [], set()
    while ranked and len(selected) < limit:
        candidate = max(ranked, key=lambda item:(len(item[2]-seen), len(item[2]), -item[0]))
        page, anchor, names = candidate
        selected.append({'page':page,'anchor':anchor})
        seen.update(names)
        ranked = [r for r in ranked if abs(r[0]-page) > 1]
    return selected


def select_contexts(record, query, model=None, max_contexts=3, max_chars=5200, previous_anchors=()):
    ranked = rank(record, query, model)
    anchors = []
    for candidate in ranked:
        if all(abs(candidate['index']-other['index']) > 18 for other in anchors):
            anchors.append(candidate)
        if len(anchors) >= max_contexts:
            break
    replaced = None
    seen = set(previous_anchors)
    if len(anchors) == 2 and anchors[1]["line"] in seen:
        alternate = next((r for r in ranked if r["line"] not in seen
                          and abs(r["index"] - anchors[0]["index"]) > 18), None)
        if alternate is not None:
            replaced = anchors[1]["line"]
            anchors[1] = alternate
    groups, rows, used = [], {}, 0
    per_group = max_chars//max(1, len(anchors))
    for anchor in anchors:
        # Allocate around the hit, never consume the budget on a prefix and lose it.
        i, selected, cost = anchor['index'], [], 0
        order = [i] + [j for d in range(1, 19) for j in (i+d, i-d) if 0 <= j < len(record['lines'])]
        for index in order:
            row = record['lines'][index]
            size = len(row['text']) + 50
            if cost + size > per_group or used + size > max_chars:
                continue
            selected.append(index)
            cost += size
            used += size
        chosen = [record['lines'][j] for j in sorted(selected)]
        rows.update({r['line']:r for r in chosen})
        groups.append({'anchor_line': anchor['line'], 'lines':[r['line'] for r in chosen],
                       'score':anchor.get('score'), 'query':query})
        if replaced is not None and anchor is anchors[1]:
            groups[-1]["replaces_anchor"] = replaced
    return [rows[k] for k in sorted(rows)], groups, len(ranked)
