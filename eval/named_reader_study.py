"""Verify the two local review experiments and the two web analyses without exporting code or prompts."""
import argparse
from collections import Counter
from hashlib import sha256
import json

from jsonschema import validate

from eval.consecutive_runs import measure
from eval.model_identity import audit
from eval.search_target_study import PUBLIC as PARENTS, RUNS
from eval.verdict_reference import expected_verdict
from eval.vm_input_runs import require
from lab_web.cases import ROOT, directory, read, records_for
from scripts.report_experiment_receipt import additional_measurements
from stealer_agent.journal import canonical, dump_json, verified_entries
from stealer_agent.named_reader_review import PHASE
from stealer_agent.role_evidence import COLLECT, review_pair

PUBLIC = PARENTS.with_name("named-reader-study.json")
REPLAYS = ROOT / "private/reader-role-replays"
PAIR = REPLAYS / "pair_3060c52d3ed9/events.jsonl"
ROLES = REPLAYS / "roles_556ac71f540c/events.jsonl"
LIVE = ("20261130T123558_7c0c36d7", "20261130T124251_6ba6036e")
CONTROL = ROOT / "eval/adjudications/named-reader-control.json"


def digest(value):
    return sha256(canonical(value)).hexdigest()


def entries(path):
    with path.open("rb") as stream:
        return list(verified_entries(stream))


def response(request, reply, model):
    require(request["event"] == "model_request" and reply["event"] == "model_response"
            and request["phase"] == reply["phase"] and request["step"] == reply["step"]
            and digest(request["messages"]) == request["messages_sha256"]
            and digest(request["schema"]) == request["schema_sha256"], "Different request or reply")
    metrics = reply["metrics"]
    require(metrics["done"] and metrics["served_model"] == model
            and json.loads(metrics["raw_response"]) == reply["action"], "Ollama JSON mismatch")
    validate(reply["action"], request["schema"])
    return reply["action"]


def collect_replays():
    parents = {r["run"]: r for r in read(PARENTS)}
    originals, catalogs, previous = {}, {}, []
    for run in RUNS:
        path = directory(run) / "events.jsonl"
        log = entries(path)
        require(sha256(path.read_bytes()).hexdigest() == parents[run]["journal_sha256"], "Wrong parent")
        req, reply, checked = log[337:340]
        report = log[-1]["result"]
        require(log[-1]["event"] == "run_finished" and checked["claim"] == "C3" and checked["role"] == COLLECT
                and req["phase"] == "verdict_role_evidence", "Wrong parent decision")
        model = report["model"]["tag"]
        answer = response(req, reply, model)
        coords = {r[0]: r[2] for r in json.loads(req["messages"][-1]["content"])["cited_rows"]}
        previous.append({"run": run, "event": checked["sequence"], "status": checked["status"],
                         "source_line": coords.get(answer["sensitive_source"]), "read_line": coords.get(answer["read"])})
        originals[run] = req
        catalogs[run] = {c["id"]: c for c in report["analysis"]["claims"]}
    pair, roles = entries(PAIR), entries(ROLES)
    for log in (pair, roles):
        require(log[0]["event"] == "started" and log[0]["runs"] == list(RUNS) and log[-1]["event"] == "finished"
                and all(p["model_digest"] == log[0]["model_digest"] for p in parents.values()), "Unbound replay")
    matrix = []
    for req, reply in zip(pair[1:-1:2], pair[2:-1:2], strict=True):
        wording, source = req["claim_run"], req["source_run"]
        parent = originals[source]
        payload = json.loads(parent["messages"][-1]["content"])
        other = json.loads(originals[wording]["messages"][-1]["content"])
        require([[r[0], *r[2:]] for r in payload["cited_rows"]] == [[r[0], *r[2:]] for r in other["cited_rows"]],
                "Source text or coordinates changed")
        payload["claim"] = other["claim"]
        require(req["messages"][:-1] == parent["messages"][:-1] and req["messages"][-1]["role"] == "user"
                and json.loads(req["messages"][-1]["content"]) == payload and req["schema"] == parent["schema"]
                and req["evidence"] == parent["evidence"], "Crossed inputs differ from originals")
        answer = response(req, reply, model)
        lines = {row[0]: row[2] for row in payload["cited_rows"]}
        matrix.append({"wording": wording, "source_ids": source, "rows": len(lines), "supports": answer["supports"],
                       "source_line": lines.get(answer["sensitive_source"]), "read_line": lines.get(answer["read"]),
                       "messages_sha256": req["messages_sha256"], "reply_sha256": reply["sha256"]})
    decisions = []
    stream = iter(roles[1:-1])
    for saved in (e for e in roles if e["event"] == "review"):
        run, cid = saved["run"], saved["decision"]["claim"]
        def call(messages, schema, phase, evidence):
            req, reply = next(stream), next(stream)
            require(phase == req["phase"] == PHASE and (run, cid) == (req["run"], req["claim"])
                    and (messages, schema, evidence) == (req["messages"], req["schema"], req["evidence"]),
                    "Reader selection got different model inputs")
            return response(req, reply, model)
        decision = review_pair(catalogs[run][cid], COLLECT, records_for(run),
                               parents[run]["sample_sha256"], call, named_readers=True)
        require(saved == next(stream) and decision == saved["decision"], "Evidence review changed")
        decisions.append({"run": run, "claim": cid, "status": decision["status"],
                          "lines": [w["line"] for w in decision["witnesses"]], "event_sha256": saved["sha256"]})
    require(next(stream, None) is None, "Unconsumed evidence review")
    return {"previous": previous, "matrix": matrix, "decisions": decisions, "model_digest": pair[0]["model_digest"],
            "journals": {p.parent.name: sha256(p.read_bytes()).hexdigest() for p in (PAIR, ROLES)}}


def collect_live(run):
    data = audit(run, include_choices=True)
    folder = directory(run)
    checked = measure(folder / "events.jsonl", data["sample_sha256"])
    require(checked["isolated"] and checked["journal_tip"], "Missing VM or terminal evidence")
    report = read(folder / "report.private.json")
    analysis = report["analysis"]
    roles = analysis.get("role_checks", [])
    logs = entries(folder / "events.jsonl")
    for req, reply in zip(logs, logs[1:]):
        if req["event"] == "model_request" and req["phase"] == PHASE:
            response(req, reply, report["model"]["tag"])
    require([r for r in roles if r.get("basis") == PHASE] ==
            [{k: e[k] for k in ("role", "claim", "status", "witnesses", "basis")} for e in logs
             if e["event"] == "verdict_role_checked" and e.get("basis") == PHASE], "Role trace changed")
    from eval.role_line_study import replay_screen
    if "role_checks" in analysis:
        _, replayed, _ = replay_screen(run, logs, analysis, data["sample_sha256"], require_link_read=True)
        require(replayed == roles, "Roles differ from original model choices")
    scans = additional_measurements(folder, report, data["journal_sha256"]).get("subsequent_vm_yara_scans", [])
    version, = [e for e in logs if e["event"] == "source_version"]
    return {**{k: data[k] for k in ("run", "sample", "sample_sha256", "source_sha256", "journal_sha256",
            "other_config_sha256", "model_digest", "requests", "responses", "dispatches", "observations",
            "seconds", "exposure", "status", "verdict", "tool_errors")},
            "isolated": checked["isolated"], "terminal": checked["journal_tip"],
            "reader_sha256_at_start": version["files"]["stealer_agent/named_reader_review.py"],
            "actions": dict(Counter(s["action"] for s in data["react_choices"] if s["observation"] is not None)),
            "kept_claims": len(analysis["claims"]), "rejected_claims": len(analysis.get("rejected_claims", [])),
            "reader_calls": data["phases"].get(PHASE, 0),
            "reader_checks": [r for r in roles if r.get("basis") == PHASE],
            "kept_roles": analysis.get("verdict_support"), "missing": analysis.get("verdict_support_missing"),
            "yara": [{k: s[k] for k in ("matched", "scan_journal_sha256")} for s in scans]}


def control_arguments():
    """Post-run technical review of one retained claim, using the invocation and its overload."""
    run = LIVE[0]
    report = read(directory(run) / "report.private.json")
    require(report["sample_sha256"] == read(CONTROL)["sha256"], "Wrong control")
    claim, = [c for c in report["analysis"]["claims"] if c["id"] == "C5"]
    ref, = claim["evidence"]
    source = records_for(run)[ref["evidence_id"]]
    lines = source["line_map"]
    require(source["tool"] == "decompile_dotnet" and ref["line"] <= 630 <= ref["end_line"]
            and ref["quote"] == "\n".join(lines[n] for n in range(ref["line"], ref["end_line"] + 1))
            and 'DumpError("1012", string.Format(' in lines[630] and '{ _keyFile }' in lines[630]
            and 'DumpError(string errorNumber, string message)' in lines[832], "Control call or signature differs")
    return {"run": run, "claim": claim["id"], "claim_text": claim["text"],
            "output_sha256": source["output_sha256"], "cited_span": [ref["line"], ref["end_line"]],
            "invocation": 630, "signature": 832, "line_sha256": [digest(lines[n]) for n in (630, 832)]}


def score(data):
    parents = read(PARENTS)
    replay = data["replay"]
    matrix, decisions = replay["matrix"], replay["decisions"]
    require(len(matrix) == 4 and {(x["wording"], x["source_ids"]) for x in matrix} == {(a,b) for a in RUNS for b in RUNS}
            and all(x["rows"] == 54 for x in matrix), "Incomplete paired comparison")
    reference = read(ROOT / "eval/reference_units/gomorrah.atomic-v1.json")
    origins = read(ROOT / "eval/adjudications/reader-origin-protocol.json")["known_constructor_rows"]
    units = {u["id"]: u["source_references"] for u in reference["units"]}
    targets = {product.lower(): [int(n), *(r["line"] for r in units[product.lower() + "-password_value"])]
               for n, product in origins.items()}
    cases = [(run, cid, targets[product]) for run in RUNS for cid, product in (("C1", "opera"), ("C3", "chrome"))]
    require([(d["run"], d["claim"]) for d in decisions] == [(r,c) for r,c,_ in cases] + [(RUNS[1], "C26")],
            "Missing or additional decision")
    matches = sum(d["status"] == "supported_by_review" and d["lines"] == coords
                  for d, (_, _, coords) in zip(decisions[:-1], cases, strict=True))
    require(decisions[-1]["status"] == "no_bound_reader" and not decisions[-1]["lines"], "Indirect origin accepted")
    live = data["web"]
    require([r["run"] for r in live] == list(LIVE) and live[0]["sample_sha256"] == read(CONTROL)["sha256"]
            and live[1]["sample_sha256"] == reference["sample_sha256"]
            and all(r["model_digest"] == replay["model_digest"] for r in live + parents), "Different files or model")
    results = []
    details = data["control_arguments"]
    require(details["run"] == LIVE[0] and details["claim"] == "C5" and "'1012'" in details["claim_text"]
            and details["cited_span"][0] <= details["invocation"] <= details["cited_span"][1] < details["signature"],
            "Wrong control claim/citation")
    for r in live:
        require(r["isolated"] and r["terminal"] and r["dispatches"] == r["observations"] == sum(r["actions"].values())
                and r["requests"] == r["responses"] and not any(r["exposure"].values()), "Incomplete live receipts")
        label = expected_verdict(ROOT, r["sample_sha256"])
        require(label is not None, "Missing external label")
        results.append({"sample": r["sample"], "expected": label, "actual": r["verdict"],
                        "strict_correct": r["status"].startswith("completed") and r["verdict"] == label})
    return {"historical_matches": matches, "historical_eligible": len(cases), "web": results}


def published():
    data = read(PUBLIC)
    result = score(data)
    return {**result, "decisions": data["replay"]["decisions"],
            "web": [{**grade, **{k: row[k] for k in ("run", "reader_calls", "responses", "observations", "missing")}}
                    for row, grade in zip(data["web"], result["web"], strict=True)]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--collect", action="store_true")
    group.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    if args.collect or args.verify_private:
        collected = {"replay": collect_replays(), "web": [collect_live(run) for run in LIVE],
                     "control_arguments": control_arguments()}
        score(collected)
        if args.collect and not PUBLIC.exists():
            dump_json(PUBLIC, collected)
        require(read(PUBLIC) == collected, "Published receipt differs from private journals")
    print(json.dumps(score(read(PUBLIC)), indent=2))
