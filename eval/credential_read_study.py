"""Compare Qwen's source-bound collection choice to an existing label on real reports."""

import argparse
import copy
import json
import re
import uuid
from hashlib import sha256

from jsonschema import Draft202012Validator

from lab_web.cases import ROOT, read, records_for
from stealer_agent import collection_basis as basis
from stealer_agent.journal import (
    Journal,
    canonical,
    dump_json,
    record_model_request,
    verify_journal,
)
from stealer_agent.redaction import redact_document
from stealer_agent.transport import OllamaClient
from stealer_agent.verdict_support import SUPPORT_KEYS

PLAN = ROOT / "eval/adjudications/credential-read-protocol.json"
PUBLIC = ROOT / "deliverables/real-demo-evidence/credential-read-study.json"
EXPLICIT = PUBLIC.with_name("credential-read-explicit-operations.json")
TRIALS = ROOT / "private/credential-read"
CONFIG = ROOT / "config/host.web.example.json"


def require(value, reason):
    if not value:
        raise ValueError(reason)


def digest(value):
    return sha256(canonical(value)).hexdigest()


def source(run):
    folder = ROOT / "runs" / run
    records = records_for(run)
    data = (folder / "events.jsonl").read_bytes()
    events = list(map(json.loads, data.splitlines()))
    report = events[-1]["result"]
    published = read(PUBLIC.parent / f"web-{run}.json")
    require(
        sha256(data).hexdigest() == published["journal_sha256"]
        and report["run_id"] == run,
        "Unexpected journal",
    )
    selected = {
        e["fact_id"]: e["claim_id"]
        for e in events
        if e["event"] == "operation_review_decision" and e["selected"]
    }
    analysis = report["analysis"]
    options = basis.choices(
        analysis["claims"], records, report["sample_sha256"], selected
    )
    return report, options, events, published["journal_sha256"]


def measure(call, model_digest, variant):
    plan = read(PLAN)
    old, later = plan["label_run"], plan["later_run"]
    known = next(
        c for c in read(ROOT / plan["original_label"])["cases"] if c["run"] == old
    )
    (probe,) = [
        p
        for p in known["probes"]
        if p["claim"] == plan["label_claim"] and p["role"] == SUPPORT_KEYS[0]
    ]
    original, old_options, _, old_hash = source(old)
    current, new_options, events, new_hash = source(later)
    require(
        original["model"]["digest"] == current["model"]["digest"] == model_digest
        and original["sample_sha256"] == current["sample_sha256"],
        "Different model or sample",
    )
    (reference,) = [
        c for c in original["analysis"]["claims"] if c["id"] == probe["claim"]
    ]
    require(
        probe["expected"] is True and digest(reference) == probe["claim_sha256"],
        "Different reference claim",
    )

    def signature(c):
        return digest(
            [
                c["text"],
                [
                    [r["line"], r.get("end_line", r["line"]), r["quote"]]
                    for r in c["evidence"]
                ],
            ]
        )

    (target,) = [
        c["id"]
        for c in current["analysis"]["claims"]
        if signature(c) == signature(reference)
    ]
    require(
        target in {o["claim"] for o in new_options}
        and reference["id"] in {o["claim"] for o in old_options},
        "Labeled read absent from the options",
    )
    prompts = [
        old_options,
        new_options,
        new_options[::-1],
        [o for o in new_options if o["claim"] != target],
    ]
    arms = []
    for label, options, expected in zip(
        plan["arms"], prompts, [reference["id"], target, target, "none"], strict=True
    ):
        messages, schema = basis.request(options)
        if variant == "initial":
            messages = [
                {"role": "system", "content": basis.SYSTEM},
                {
                    "role": "user",
                    "content": json.dumps(
                        [
                            {k: i[k] for k in ("claim", "operation", "table", "fields")}
                            for i in options
                        ]
                    ),
                },
            ]
        answer, metrics = call(label, messages, schema)
        arms.append(
            {
                "arm": label,
                "options": options,
                "expected": expected,
                **basis.decision(options, answer),
                "metrics": metrics,
            }
        )
    req, resp = [e for e in events if e.get("phase") == "card_verdict"]
    messages = req["messages"]
    items = json.loads(messages[1]["content"])
    require(
        items
        == [
            {k: c[k] for k in ("id", "kind", "text")}
            for c in current["analysis"]["claims"]
            if c["kind"] == "behavior"
        ]
        and redact_document(items)[0] == items
        and all("\n" not in c["text"] for c in items),
        "Unexpected synthesis features",
    )
    schema = copy.deepcopy(req["schema"])
    basis.reserve(schema, arms[1])
    answer, usage = call("synthesis", messages, schema)
    citations, collection = basis.attach(
        answer["verdict_claim_ids"], answer[SUPPORT_KEYS[0]], arms[1]
    )
    old_verdict = current["analysis"]
    controls = []
    for run in plan["negative_scope_checks"]:
        r, options, _, journal_hash = source(run)
        controls.append(
            {
                "run": run,
                "sample": r["sample"],
                "journal_sha256": journal_hash,
                "options": len(options),
            }
        )
    return {
        "model_digest": model_digest,
        "sample_sha256": current["sample_sha256"],
        "plan_sha256": sha256(PLAN.read_bytes()).hexdigest(),
        "journals": {old: old_hash, later: new_hash},
        "claim_signature": signature(reference),
        "controls": controls,
        "arms": arms,
        "synthesis": {
            "run": later,
            "feature_count": len(items),
            "messages_sha256": digest(messages),
            "old_proposal": resp["action"]["verdict"],
            "old_final": old_verdict["verdict"],
            "old_collection": old_verdict["verdict_support"][SUPPORT_KEYS[0]],
            "old_final_citations": old_verdict["verdict_claim_ids"],
            "new_proposal": answer["verdict"],
            "synthesis_citations": answer["verdict_claim_ids"],
            "reserved_citations": citations,
            "synthesis_collection": answer[SUPPORT_KEYS[0]],
            "combined_collection_proposals": collection,
            "synthesis_max_citations": schema["properties"]["verdict_claim_ids"][
                "maxItems"
            ],
            "metrics": usage,
        },
    }


def exchange(ask, reply, name, messages, schema):
    require(
        ask["event"] == "model_request"
        and ask["phase"] == name
        and ask["step"] == reply["step"]
        and reply["event"] == "model_response"
        and reply["phase"] == name
        and ask["messages"] == messages
        and ask["schema"] == schema
        and ask["messages_sha256"] == digest(messages)
        and ask["schema_sha256"] == digest(schema),
        "Different model exchange",
    )
    answer, metrics = reply["action"], reply["metrics"]
    require(
        json.loads(metrics["raw_response"]) == answer,
        "Decision differs from Ollama JSON",
    )
    Draft202012Validator(schema).validate(answer)
    return answer, {
        k: metrics[k] for k in ("latency_s", "prompt_tokens", "completion_tokens")
    }


def replay(folder):
    path = folder / "events.jsonl"
    verify_journal(path)
    events = list(map(json.loads, path.read_bytes().splitlines()))
    require(
        events[0]["event"] == "started"
        and events[-1]["event"] == "finished"
        and events[0]["plan_sha256"] == sha256(PLAN.read_bytes()).hexdigest()
        and len(events) == 12,
        "Incomplete trial",
    )
    steps = iter(events[1:-1])
    data = measure(
        lambda *args: exchange(next(steps), next(steps), *args),
        events[0]["model_digest"],
        events[0].get("variant", "initial"),
    )
    return {
        **data,
        "trial": folder.name,
        "trial_journal_sha256": sha256(path.read_bytes()).hexdigest(),
    }


def live():
    client = OllamaClient(read(CONFIG))
    metadata = client.inspect()
    log = Journal(TRIALS / ("trial_" + uuid.uuid4().hex[:12]))
    log.append(
        "started",
        model_digest=metadata["digest"],
        plan_sha256=sha256(PLAN.read_bytes()).hexdigest(),
        config_sha256=sha256(CONFIG.read_bytes()).hexdigest(),
        variant="explicit",
    )

    def call(name, messages, schema):
        step = log.sequence
        ask = record_model_request(
            log, step=step, phase=name, messages=messages, schema=schema, evidence=[]
        )
        answer, usage = client.chat(messages, schema)
        reply = log.append(
            "model_response", step=step, phase=name, action=answer, metrics=usage
        )
        return exchange(ask, reply, name, messages, schema)

    try:
        measure(call, metadata["digest"], "explicit")
        log.append("finished")
        return replay(log.directory)
    finally:
        client.unload()


def verify(data):
    plan = read(PLAN)
    require(
        data["plan_sha256"] == sha256(PLAN.read_bytes()).hexdigest()
        and [a["arm"] for a in data["arms"]] == plan["arms"],
        "Changed experiment plan",
    )
    old, later = plan["label_run"], plan["later_run"]
    require(
        set(data["journals"]) == {old, later}
        and re.fullmatch(r"trial_[0-9a-f]{12}", data["trial"])
        and all(
            re.fullmatch(r"[0-9a-f]{64}", data[key])
            for key in ("trial_journal_sha256", "claim_signature")
        ),
        "Incomplete source or trial identity",
    )
    for run, checksum in data["journals"].items():
        r = read(PUBLIC.parent / f"web-{run}.json")
        require(
            (checksum, data["model_digest"], data["sample_sha256"])
            == (r["journal_sha256"], r["model_digest"], r["sha256"]),
            "Wrong parent report",
        )
    require(
        [c["run"] for c in data["controls"]] == plan["negative_scope_checks"],
        "Different controls",
    )
    for c in data["controls"]:
        parent = read(PUBLIC.parent / f"web-{c['run']}.json")
        require(
            (c["sample"], c["journal_sha256"], c["options"], data["model_digest"])
            == (parent["sample"], parent["journal_sha256"], 0, parent["model_digest"]),
            "Different control source",
        )
    original, current, reverse, absent = data["arms"]
    (probe,) = [
        p
        for c in read(ROOT / plan["original_label"])["cases"]
        if c["run"] == old
        for p in c["probes"]
        if p["claim"] == plan["label_claim"] and p["role"] == SUPPORT_KEYS[0]
    ]
    (reference,) = [o for o in original["options"] if o["claim"] == plan["label_claim"]]
    require(
        probe["expected"]
        and [reference["query"], reference["call"]]
        == [r[0] for r in probe["ranges"][-2:]],
        "Published coordinates differ from the earlier development label",
    )
    keys = ("operation", "table", "fields", "query", "call")
    (target,) = [
        o["claim"]
        for o in current["options"]
        if all(o[k] == reference[k] for k in keys)
    ]
    require(
        [a["expected"] for a in data["arms"]]
        == [reference["claim"], target, target, "none"]
        and reverse["options"] == current["options"][::-1]
        and absent["options"]
        == [o for o in current["options"] if o["claim"] != target],
        "Different controls or expected labels",
    )
    for a in data["arms"]:
        require(
            len({o["claim"] for o in a["options"]}) == len(a["options"]),
            "Duplicate choices",
        )
        require(
            all(
                o["query"] <= o["call"]
                and o["operation"] in ("sql_select", "sql_fetchall")
                and re.fullmatch(r"[0-9a-f]{64}", o["output_sha256"])
                for o in a["options"]
            ),
            "Invalid witness",
        )
        require(
            basis.decision(a["options"], {"claim": a["choice"]})
            == {k: a[k] for k in ("choice", "status", "witnesses")},
            "Decision no longer matches evidence",
        )
    s = data["synthesis"]
    parent = read(PUBLIC.parent / f"web-{later}.json")
    require(
        s["run"] == later
        and s["old_final"] == parent["verdict"]
        and s["old_collection"] == parent["support_after_recovery"][SUPPORT_KEYS[0]]
        and 0 < s["feature_count"] <= parent["accepted_claims"]
        and len(s["synthesis_citations"]) <= s["synthesis_max_citations"]
        and s["synthesis_max_citations"]
        == 10
        - parent["send_citation_budget"]["reserved"]
        - (current["status"] == "confirmed"),
        "Different synthesis scope",
    )
    require(
        basis.attach(
            s["synthesis_citations"], s["synthesis_collection"], data["arms"][1]
        )
        == (s["reserved_citations"], s["combined_collection_proposals"])
        and len(s["reserved_citations"]) <= 10,
        "Invalid citation allocation",
    )
    return data


def comparison():
    initial, explicit = (verify(read(p)) for p in (PUBLIC, EXPLICIT))
    for key in (
        "model_digest",
        "sample_sha256",
        "claim_signature",
        "journals",
        "controls",
    ):
        require(initial[key] == explicit[key], "Different comparison sources")
    for key in ("feature_count", "messages_sha256", "old_final_citations"):
        require(
            initial["synthesis"][key] == explicit["synthesis"][key],
            "Different synthesis input",
        )
    require(
        initial["trial_journal_sha256"] != explicit["trial_journal_sha256"]
        and [a["options"] for a in initial["arms"]]
        == [a["options"] for a in explicit["arms"]],
        "Different comparison inputs",
    )
    return {"initial": initial, "explicit": explicit}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--live", action="store_true")
    modes.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    data = verify(live() if args.live else read(EXPLICIT))
    if args.live:
        dump_json(EXPLICIT, data)
    initial = verify(read(PUBLIC))
    if args.verify_private:
        require(replay(TRIALS / data["trial"]) == data, "Different private trial")
        require(replay(TRIALS / initial["trial"]) == initial, "Different initial trial")
    comparison()
    for label, d in (("initial", initial), ("explicit", data)):
        print(
            label,
            [(r["arm"], r["expected"], r["choice"], r["status"]) for r in d["arms"]],
            d["synthesis"]["new_proposal"],
        )
