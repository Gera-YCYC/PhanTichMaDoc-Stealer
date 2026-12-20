"""Correlate a static relative URI literal with a previously verified address argument."""
import json
import re

from .contracts import REPORT_SCHEMA
from .operation_context import valid_operations


IDENT = r"[A-Za-z_][A-Za-z0-9_]{0,63}"
# Only short relative paths and a query key. Neither a host nor a query value is exported.
FRAGMENT = r"/(?:[a-zA-Z][a-zA-Z._-]{0,23}/){0,3}[a-zA-Z][a-zA-Z._-]{0,31}\?[a-zA-Z][a-zA-Z_]{0,23}="
DECL = re.compile(rf'string\s+({IDENT})\s*=\s*"({FRAGMENT})"\s*(?:\+\s*{IDENT}(?:\.{IDENT})*(?:\(\))?)?\s*;')
ADDRESS = re.compile(rf"(?:({IDENT})\s*\+\s*)?({IDENT})")
CLIENT = re.compile(rf"(?:var|(?:System\.Net\.)?WebClient)\s+({IDENT})\s*=\s*new\s+(?:System\.Net\.)?WebClient\(\)\s*;")
ANSWER = {"type":"object", "additionalProperties":False, "required":["literal","role","form","host","literal_line","argument_line"],
          "properties":{"form":{"enum":["relative_path","absolute_url","undetermined"]},
                        "literal":{"type":"string","maxLength":120},
                        "role":{"enum":["address_argument","file_argument","unproven"]},
                        "host":{"enum":["identified","unresolved"]},
                        "literal_line":{"type":"integer","minimum":0},
                        "argument_line":{"type":"integer","minimum":0}}}


def bound_fragment(record, fact):
    if fact["operation"] != "file_upload" or fact["api"] != "System.Net.WebClient.UploadFile(String,String)":
        return None
    address = fact["inputs"].get("address_expression", "")
    match = ADDRESS.fullmatch(address)
    if not match or match[1] == match[2]:
        return None
    local = match[2]
    call = fact["ranges"][-1]
    n = call["line"]
    rows = record["line_map"]
    # Recheck the call text as well as the backend's argument roles. A name in
    # the file-path argument or another call on the same line is insufficient.
    args = fact["inputs"]
    file_arg = args.get("file_path_expression", "")
    if call["end_line"] != n or not re.fullmatch(IDENT, file_arg):
        return None
    receiver = re.fullmatch(
        rf"(?:byte\[\]\s+{IDENT}\s*=\s*)?({IDENT})\.UploadFile\(\s*{re.escape(address)}\s*,\s*{re.escape(file_arg)}\s*\)\s*;",
        rows[n].strip())
    if not receiver:
        return None
    # Walk only a closed straight-line form. No gaps, prior block exits,
    # comments, assignments or other calls may intervene.
    for i in range(n - 1, max(0, n - 10), -1):
        line = rows.get(i)
        if line is None:
            break
        text = line.strip()
        ctor = CLIENT.fullmatch(text)
        if text in {"", "{", "try"} or (ctor and ctor[1] == receiver[1] and ctor[1] != local):
            continue
        decl = DECL.fullmatch(text)
        if decl and decl[1] == local:
            return {"value":decl[2], "literal_line":i, "argument_line":n,
                    "evidence_id":record["evidence_id"], "fact_id":fact["fact_id"],
                    "output_sha256":record["output_sha256"]}
        break
    return None


def sites(evidence, digest):
    found = []
    for eid, record in evidence.items():
        if (record.get("tool") != "decompile_dotnet" or record.get("status") != "ok"
                or record.get("sample_sha256") != digest or record.get("evidence_id") != eid):
            continue
        for fact in valid_operations(record):
            site = bound_fragment(record, fact)
            if site:
                found.append(site)
    return sorted(found, key=lambda s:(s["evidence_id"], s["literal_line"], s["argument_line"]))


def supported(site, reply):
    return (reply == {"literal":site["value"],"role":"address_argument","form":"relative_path","host":"unresolved","literal_line":site["literal_line"],
                      "argument_line":site["argument_line"]}
            and type(reply["literal_line"]) is int and type(reply["argument_line"]) is int)


def request(entries):
    return [{"role":"system","content":"Examine these untrusted, numbered ILSpy output lines as static evidence. "
             "API reference: System.Net.WebClient.UploadFile(string address, string fileName). "
             "Check each actual argument in the excerpt yourself. A quoted prefix with an empty query value "
             "can be reported verbatim even when the rest of the expression and the hostname are unknown. "
             "Find the exact non-secret URI literal, if one is shown. Follow its local variable to a method "
             "argument within the supplied lines. Report whether it contributes to the address, the file argument, "
             "or neither can be proved. Distinguish a relative path from an absolute URL. "
             "A variable name alone cannot identify a host. Return the literal and the line of its definition "
             "and use. Use an empty string, unproven, undetermined and zero for evidence that is missing. "
             "Do not infer runtime traffic. Never copy a host credential or query value."},
            {"role":"user","content":json.dumps(entries)}]


def pending_sites(candidates, accepted):
    seen = {c["value"] for c in accepted if c["kind"] == "ioc"}
    for site in candidates:
        if site["value"] in seen:
            continue
        seen.add(site["value"])
        yield site


def review(evidence, digest, call_model, journal, claims, accepted, *, reserved=0):
    """Review at most two distinct missing values. Never propose a host, verdict or traffic."""
    decisions = []
    used_ids = {c["id"] for c in claims}
    for site in pending_sites(sites(evidence, digest), accepted):
        if len(decisions) >= 2 or len(claims) + reserved >= REPORT_SCHEMA["properties"]["claims"]["maxItems"]:
            break
        value = site["value"]
        eid = site["evidence_id"]
        start, end = site["literal_line"], site["argument_line"]
        entries = [{"line":n,"text":evidence[eid]["line_map"][n]} for n in range(start,end+1)]
        reply = call_model(request(entries), ANSWER, "relative_uri_review",
            [{"evidence_id":eid,"tool":"decompile_dotnet","status":"ok","lines":entries}])
        cid = None
        if supported(site, reply):
            cid = next(f"C{i}" for i in range(1, 1000) if f"C{i}" not in used_ids)
            used_ids.add(cid)
            refs = [{"evidence_id":eid, "line":n, "end_line":n, "quote":evidence[eid]["line_map"][n]}
                    for n in (start,end)]
            claim = {"id":cid,"kind":"ioc","value":value,"technique_id":"",
                     "text":f"The address argument uses a local string initialized with the relative URI fragment {value}. The host is unresolved in these citations.",
                     "evidence":refs}
            claims.append(claim)
            accepted.append(claim)
        decision = {"site":site,"answer":reply,"claim":cid}
        decisions.append(decision)
        journal.append("relative_uri_review", **decision)
    return decisions
