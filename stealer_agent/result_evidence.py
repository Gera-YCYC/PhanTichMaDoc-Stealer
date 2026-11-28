"""Join two existing VM certificates with a content-flow certificate at the same call sites."""
from hashlib import sha256
from .journal import canonical


def checked_flow(record, argument, path):
    w = record.get("result_flow")
    if not argument or not path or not isinstance(w, dict) or w.get("backend") != "static-processed-write/1":
        return None
    if (any(w.get(k) != record.get(k) for k in ("evidence_id", "sample_sha256", "output_sha256"))
            or w.get("row_id") != argument["refs"][0]["fact"] or w.get("path_id") != path["refs"][0]["fact"]
            or w.get("proof_id") != "value_" + sha256(canonical({k:v for k,v in w.items() if k != "proof_id"})).hexdigest()[:16]):
        return None
    sites = w.get("roles", {})
    if set(sites) != {"operation","transform_return","invocation","format","producer_return","producer_call","writer_call","write"}:
        return None
    if (sites["operation"] != argument["roles"]["operation"] or sites["invocation"] != argument["roles"]["argument"]
            or [sites[k] for k in ("producer_call","writer_call","write")] !=
               [path["roles"][k] for k in ("source_call","writer_call","write")]):
        return None
    ranges, calls = w.get("ranges"), w.get("calls")
    if not isinstance(ranges, list) or len(ranges) != 6 or not isinstance(calls, list) or not 1 <= len(calls) <= 16:
        return None
    numbers, refs = set(), []
    for span in ranges:
        if not isinstance(span, list) or len(span) != 2 or not all(type(i) is int for i in span):
            return None
        a,b = span
        if not 0 < a <= b < a+40:
            return None
        numbers.update(range(a,b+1))
        refs.append({"eid":w["evidence_id"], "tool":record["tool"], "output_sha256":w["output_sha256"],
                     "fact":w["proof_id"], "line":a, "end":b})
    if any(type(n) is not int or n not in numbers for n in sites.values()):
        return None
    if not any(c.get("call") == sites["writer_call"] and c.get("same_binding") is True for c in calls):
        return None
    for c in calls:
        if (type(c.get("same_binding")) is not bool or any(type(c.get(k)) is not int for k in ("call","definition"))
                or not 0 < c["definition"] < c["call"] or c["same_binding"] != (c["definition"] == sites["producer_call"])):
            return None
        numbers.update((c["definition"],c["call"]))
    observed = record["line_map"]
    if len(numbers) > 60 or not numbers <= observed.keys():
        return None
    rows = [[n,observed[n]] for n in sorted(numbers)]
    if (any(mark in s for _,s in rows for mark in ("[REDACTED","__PRIVATE_LITERAL_","[PRIVATE_","[UNKNOWN","__UNKNOWN"))
            or sha256(canonical(rows)).hexdigest() != w.get("rows_sha256")):
        return None
    return {"roles":sites, "refs":refs, "calls":calls, "column":argument["column"]}
