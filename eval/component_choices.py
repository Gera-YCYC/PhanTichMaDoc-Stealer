"""Test whether the local reviewer requires both observed calls to identify the IPC service."""
import argparse
from hashlib import sha256
import json
import re
from uuid import uuid4

from jsonschema import validate

from eval.component_study import verify_browser
from eval.search_diversity import require
from eval.web_report_exposure import events
from eval.web_report_quality import EVIDENCE, ROOT, read
from stealer_agent.component_identity import PURPOSE, assess, role_review
from stealer_agent.journal import Journal, canonical, dump_json, record_model_request, verify_journal
from stealer_agent.transport import OllamaClient

BASE = "20261128T160111_504d3d84"
OUT = EVIDENCE / "windows-purpose-review.json"
# Masks cover one real source window. Keep the constructor in every condition.
MASKS = ((250, 252), (250, 251, 252), (250,), (250, 251))


def digest(value):
    return sha256(canonical(value)).hexdigest()


def inputs():
    source = read(EVIDENCE / f"web-{BASE}.json")
    path = ROOT / "runs" / BASE / "events.jsonl"
    require(sha256(path.read_bytes()).hexdigest() == source["journal_sha256"], "Baseline journal changed")
    req, = (e for e in events(BASE) if e.get("phase") == "component_api_review" and e["event"] == "model_request")
    payload = json.loads(req["messages"][-1]["content"])
    rows = req["evidence"]
    require(payload["code"] == rows and tuple(r["line"] for r in rows) == MASKS[1], "Different ILSpy excerpt")
    for mask in MASKS:
        visible = [r for r in rows if r["line"] in mask]
        messages, schema = role_review(visible, payload["api_glossary"], req["schema"])
        yield visible, messages, schema


def live():
    cfg = read(ROOT / "config/host.web.example.json")
    client = OllamaClient(cfg)
    model = client.inspect()["digest"]
    parent = read(EVIDENCE / f"web-{BASE}.json")
    require(model == parent["model_digest"], "Model differs from the two-pass baseline")
    journal = Journal(ROOT / "private/component-choices" / ("review_" + uuid4().hex[:12]))
    journal.append("started", baseline=BASE, parent_journal=parent["journal_sha256"], model=model)
    for idx, (rows, messages, schema) in enumerate(inputs(), 1):
        record_model_request(journal, step=idx, phase="component_api_review",
                             messages=messages, schema=schema, evidence=rows)
        reply, stats = client.chat(messages, schema)
        journal.append("model_response", step=idx, action=reply, metrics=stats)
        validate(reply, schema)
    journal.append("finished")
    print(journal.directory.name)


def replay_gate(run, checks):
    """Keep other report conditions fixed, varying only the ILSpy rows available to assess()."""
    from lab_web.cases import records_for, trusted_report
    report = trusted_report(run)
    analysis = report["analysis"]
    original = analysis["component_assessment"]
    ref, = original["refs"]
    source = records_for(run)[ref["eid"]]
    trace = [e for e in events(run) if e.get("phase") in ("component_function", "component_api_review")]
    for check in checks:
        recorded = iter(trace)
        phases = []
        def replay(messages, schema, phase, rows):
            req, reply = next(recorded), next(recorded)
            require((req["event"], req["messages"], req["schema"], req["evidence"], req["phase"]) ==
                    ("model_request", messages, schema, rows, phase) and reply["event"] == "model_response"
                    and reply["phase"] == phase and req["step"] == reply["step"], "Different component review")
            phases.append(phase)
            return reply["action"]
        lines = {n:source["line_map"][n] for n in check["lines"]}
        proof = assess({**analysis, "verdict":original["behavior_verdict"]},
                       {ref["eid"]:{**source, "line_map":lines}}, report["file_facts"],
                       [original["reference"]], replay, method=original["method"])
        check["source_gate"] = {"status":proof["status"], "replayed_calls":len(phases)}


def collect(trial, run):
    require(re.fullmatch(r"review_[0-9a-f]{12}", trial) and re.fullmatch(r"[0-9]{8}T[0-9]{6}_[0-9a-f]{8}", run),
            "Invalid trial or run identifier")
    path = ROOT / "private/component-choices" / trial / "events.jsonl"
    verify_journal(path)
    log = [json.loads(line) for line in path.read_bytes().splitlines()]
    parent = read(EVIDENCE / f"web-{BASE}.json")
    require(len(log) == 10 and log[0]["event"] == "started" and log[-1]["event"] == "finished"
            and (log[0]["baseline"], log[0]["parent_journal"], log[0]["model"]) ==
            (BASE, parent["journal_sha256"], parent["model_digest"]), "Incomplete or unbound trial")
    checks = []
    for i, (rows, messages, schema) in enumerate(inputs(), 1):
        req, resp = log[2*i-1:2*i+1]
        require(req["event"] == "model_request" and resp["event"] == "model_response"
                and req["step"] == resp["step"] == i and req["phase"] == "component_api_review"
                and (req["evidence"], req["messages"], req["schema"]) == (rows, messages, schema),
                "Mismatched source or prompt")
        validate(resp["action"], schema)
        checks.append({"lines":[r["line"] for r in rows], "response":resp["action"],
                       "prompt_sha256":digest(messages), "schema_sha256":digest(schema),
                       "usage":{k:resp["metrics"][k] for k in ("prompt_tokens","completion_tokens","latency_s")}})
    fresh = read(EVIDENCE / f"web-{run}.json")
    replay_gate(run, checks)
    from lab_web.cases import case
    live_path = ROOT / "runs" / run / "events.jsonl"
    require(sha256(live_path.read_bytes()).hexdigest() == fresh["journal_sha256"]
            and case(run)["component_assessment"] == fresh["component_assessment"], "Private web run changed")
    if fresh["component_assessment"].get("api_review"):
        req, = (e for e in events(run) if e["event"] == "model_request" and e.get("phase") == "component_api_review")
        complete = next(c for c in checks if c["lines"] == list(MASKS[1]))
        require(digest(req["messages"]) == complete["prompt_sha256"] and digest(req["schema"]) == complete["schema_sha256"],
                "The complete excerpt trial did not use the product's actual request")
    browser = read(ROOT / "evidence/local" / f"component-web-{run}.json")
    verdict_qa = browser.get("question")
    if verdict_qa:
        qpath = ROOT / "runs" / run / "questions" / verdict_qa["journal"] / "events.jsonl"
        verify_journal(qpath)
        last = json.loads(qpath.read_bytes().splitlines()[-1])
        require(last["event"] == "answered" and last["answer"]["refs"] == fresh["component_assessment"]["refs"],
                "Different final question evidence")
    old_question = read(ROOT / "evidence/local" / f"component-question-web-{BASE}.json")
    question = old_question["question"]
    question_log = ROOT / "runs" / BASE / "questions" / question["journal"] / "events.jsonl"
    verify_journal(question_log)
    old_events = [json.loads(s) for s in question_log.read_bytes().splitlines()]
    old_answer = old_events[-1]["answer"]
    proof = parent["component_assessment"]
    require(old_events[0]["run"] == BASE and old_events[0]["model"] == parent["model_digest"]
            and old_events[-1]["event"] == "answered" and old_answer["refs"] == proof["refs"]
            and old_answer["topic"] == "verdict" and proof["api_review"]["purpose"] in old_answer["text"],
            "Baseline question does not cite its own unresolved decision")
    comparison = ROOT / "evidence/local" / f"component-choices-web-{run}.json"
    return {"trial":trial, "journal_sha256":sha256(path.read_bytes()).hexdigest(), "base":BASE, "fresh":run,
            "base_journal":parent["journal_sha256"], "fresh_journal":fresh["journal_sha256"],
            "model_digest":parent["model_digest"], "checks":checks, "browser":browser,
            **({"comparison_browser":read(comparison)} if comparison.is_file() else {}),
            "baseline_question_browser":old_question, "baseline_question_sha256":sha256(question_log.read_bytes()).hexdigest()}


def score(data):
    before, after = [read(EVIDENCE / f"web-{data[k]}.json") for k in ("base","fresh")]
    require(data["base"] == BASE and data["fresh"] != BASE and before["run"] == BASE and after["run"] == data["fresh"]
            and before["sample"] == after["sample"] == "clean_ms_addinprocess.bin"
            and before["sha256"] == after["sha256"] and before["config_sha256_excluding_sample"] == after["config_sha256_excluding_sample"]
            and data["model_digest"] == before["model_digest"] == after["model_digest"]
            and data["base_journal"] == before["journal_sha256"] and data["fresh_journal"] == after["journal_sha256"],
            "Different component, model or journals")
    p, q = before["component_assessment"], after["component_assessment"]
    require(p["method"] == "windows-addin-host/2" and q["method"] == "windows-addin-host/3"
            and p["reference"] == q["reference"] and q["reference"]["sha256"] == after["sha256"]
            and p["behavior_verdict"] == q["behavior_verdict"] == "inconclusive"
            and [(r["line"],r["end"],r["output_sha256"]) for r in p["refs"]] ==
                [(r["line"],r["end"],r["output_sha256"]) for r in q["refs"]], "Different evidence at the gate")
    verify_browser(data["browser"], after["run"], q, after)
    if "comparison_browser" in data:
        require(data["comparison_browser"] == {**data["browser"], "question":None},
                "The comparison page opened a different source")
    old_web = data["baseline_question_browser"]
    old_ref, = p["refs"]
    loc = {"eid":old_ref["eid"], "lines":list(range(old_ref["line"], old_ref["end"]+1)),
           "output_sha256":old_ref["output_sha256"]}
    require(old_web["run"] == BASE and old_web["status"] == "function_unverified" and not old_web["errors"]
            and not old_web["external"] and old_web["question"]["ref"] == loc
            and old_web["screens"] == [{"width":w,"refs":[loc]} for w in (390,1360)], "Wrong baseline question source")
    require(tuple(tuple(c["lines"]) for c in data["checks"]) == MASKS, "Missing experimental condition")
    cases = []
    for check in data["checks"]:
        rows = check["lines"]
        reg, pub = 251 in rows, 252 in rows
        expected = {"registration_api":"ChannelServices.RegisterChannel" if reg else "none",
                    "publication_api":"RemotingServices.Marshal" if pub else "none",
                    "registration_line":251 if reg else 0, "publication_line":252 if pub else 0,
                    "purpose":PURPOSE if reg and pub else "insufficient"}
        gate = check["source_gate"]
        expected_gate = ({"status":q["status"], "replayed_calls":1 + int("api_review" in q)} if reg and pub else
                         {"status":"function_unverified", "replayed_calls":0})
        require(gate == expected_gate, "Source gate accepted an incomplete reference, or differs from full run")
        cases.append({"lines":rows, "expected":expected, "observed":check["response"], "gate":gate,
                      "exact":expected == check["response"]})
    return {"runs":[{"id":r["run"], "verdict":r["verdict"], "method":r["component_assessment"]["method"]}
                    for r in (before, after)], "cases":cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--live", action="store_true")
    action.add_argument("--collect", nargs=2, metavar=("TRIAL","RUN"))
    action.add_argument("--verify-private", action="store_true")
    opts = parser.parse_args()
    if opts.live:
        live()
    else:
        data = collect(*opts.collect) if opts.collect else read(OUT)
        if opts.verify_private:
            require(data == collect(data["trial"], data["fresh"]), "Trial differs from private evidence")
        result = score(data)
        if opts.collect:
            dump_json(OUT, data)
        print(json.dumps(result))
