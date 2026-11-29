"""Pack previously observed rows into one authoring request under its byte ceiling."""
import json
import re

from stealer_agent.grounding import imports_only
from stealer_agent.operation_context import BLOCKED, valid_operations


def encoded(payload):
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def refs_of(card):
    return card.get("references", [card["reference"]])


def positions(refs):
    return {n for ref in refs for n in range(ref["line"], ref["end_line"] + 1)}


def section(ref):
    return {"first_line":ref["line"], "text":ref["quote"]}


def prepare(record, sample_sha):
    """Candidates come strictly from prior search hits and validated parser operations."""
    if record.get("sample_sha256") != sample_sha or record.get("status") != "ok":
        raise ValueError("Wrong source for projection")
    anchors = {group[0]:set() for group in record.get("focus_groups", []) if group}
    for fact in valid_operations(record):
        at = fact["ranges"][-1]["line"]
        anchors.setdefault(at, set()).add(fact["operation"])
    return anchors


# Use call-like names only to propose a location to read. They are not a finding.
WORDS = re.compile(r'//.*|\#.*|"(?:\\.|[^"\\])*"|\x27(?:\\.|[^\x27\\])*\x27|\b([A-Za-z_]\w*)\s*\(')
CONTROL = {"if","for","foreach","while","with","switch","catch","using","return","sizeof","typeof","nameof"}


def call_names(line):
    return {m[1] for m in WORDS.finditer(line) if m[1] and m[1] not in CONTROL}


def lexical_anchors(record):
    return {n:names for n,line in record["line_map"].items()
            if eligible(record,n) and (names := call_names(line))}


def eligible(record, n):
    text = record["line_map"].get(n)
    if text is None or any(marker in text for marker in BLOCKED):
        return False
    if record["tool"] == "decode_python_literals":
        return (record.get("line_metadata", {}).get(n, {}).get("source_line") or 0) > 2
    return True


def pack(card, record, original, anchors, covered, used_kinds):
    """Keep each old range intact. Offer at most one independent new range."""
    refs = refs_of(card)
    eid = record["evidence_id"]
    if len(refs) >= 6 or any(r["evidence_id"] != eid for r in refs):
        return original, None
    for r in refs:
        rows = range(r["line"],r["end_line"]+1)
        if (not all(eligible(record,n) for n in rows)
                or r["quote"] != "\n".join(record["line_map"][n] for n in rows)):
            return original, None
    payload = json.loads(original)
    payload["code"] = list(map(section, refs))
    payload["coordinates"] = "Text starts at first_line. Each newline advances one line. The extra excerpt is independent."
    ceiling = len(original.encode())
    fixed = len(encoded(payload).encode()) + len(',"extra_excerpt":')
    quote_limit = 4600 - sum(len(r["quote"]) for r in refs)
    best = None
    for anchor, kinds in anchors.items():
        if anchor in covered or not eligible(record, anchor):
            continue
        start = end = anchor
        # Grow one contiguous window from the observed anchor. Do not skip a gap.
        for step in range(9):
            if step:
                left = start-1 not in covered and eligible(record,start-1)
                right = end+1 not in covered and eligible(record,end+1)
                if right and (step % 2 or not left):
                    end += 1
                elif left:
                    start -= 1
                else:
                    break
            quote = "\n".join(record["line_map"][n] for n in range(start,end+1))
            extra = {"first_line":start, "text":quote}
            size = fixed + len(encoded(extra).encode())
            if size > ceiling or len(quote) > quote_limit:
                break
            if len(quote.strip()) < 4 or imports_only(quote):
                continue
            priority = (bool(kinds-used_kinds), bool(kinds), end-start+1, -size, -anchor)
            if best is None or priority > best[0]:
                best = (priority, extra, {"evidence_id":eid, "line":start, "end_line":end,
                                              "quote":quote}, kinds)
    if best is None:
        return original, None
    _, payload["extra_excerpt"], extra, kinds = best
    covered.update(range(extra["line"],extra["end_line"]+1))
    used_kinds.update(kinds)
    return encoded(payload), extra
