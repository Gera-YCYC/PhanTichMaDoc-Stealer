"""Run and audit paired, first-attempt .NET report triage on EMBER2024."""

import argparse
from collections import Counter
from contextlib import closing, contextmanager, nullcontext
from hashlib import sha256
import json
import re
import sqlite3
import time

from jsonschema import Draft202012Validator

from stealer_agent.capa_triage import request, select
from stealer_agent.journal import Journal, canonical, dump_json, record_model_request, verified_entries
from stealer_agent.transport import OllamaClient, TransportError
from training.train_capa_ranker import BASE, PLAN, ROOT
from training.merge_capa_rows import MERGED, PROTOCOL, merged_plan


PUBLIC = ROOT / "deliverables/real-demo-evidence/ember-capa-study.json"
MERGED_PUBLIC = PUBLIC.with_name("ember-capa-merged-study.json")
PRIVATE = ROOT / "private/ember-features/first-attempts"


def digest(value):
    return sha256(canonical(value)).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


@contextmanager
def exclusive_study(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(directory / "lock.sqlite", timeout=0)) as connection:
        connection.execute("BEGIN EXCLUSIVE")
        yield


def materials(study="first"):
    require(study in ("first", "merged"), "Unknown experiment")
    merged = study == "merged"
    base = MERGED if merged else BASE
    protocol = PROTOCOL if merged else PLAN
    plan = merged_plan() if merged else json.loads(PLAN.read_bytes())
    model = json.loads((base / "model.json").read_bytes())
    cohort = json.loads((base / "cohort.json").read_bytes())
    require(model["plan_sha256"] == sha256(protocol.read_bytes()).hexdigest(), "Plan digest differs")
    require(cohort["model_sha256"] == digest(model), "Ranker digest differs")
    hashes = {r["sha256"] for r in cohort["samples"]}
    if merged:
        previous = json.loads((BASE / "cohort.json").read_bytes())
        require(hashes.isdisjoint(r["sha256"] for r in previous["samples"]), "Previously evaluated file")
    strata = {(r["week"], r["label"]) for r in cohort["samples"]}
    require(len(hashes) == len(cohort["samples"]) == 2 * len(plan["test_weeks"]) and
            strata == {(w, k) for w in plan["test_weeks"] for k in ("benign", "malicious")} and
            hashes.isdisjoint(plan["prior_project_file_hashes"]), "Cohort differs from plan")
    return plan, model, cohort


def decks(plan, model, cohort):
    weights = {name: data["weight"] for name, data in model["terms"].items()}
    for i, sample in enumerate(cohort["samples"]):
        arms = ("source", "ranked") if i % 2 == 0 else ("ranked", "source")
        for arm in arms:
            cards = select(sample["records"], weights, plan["rows_per_question"], arm)
            messages, schema = request(cards, len(sample["records"]))
            yield sample, arm, cards, messages, schema


def run(plan, model, cohort, directory):
    client = OllamaClient({"ollama_url": "http://127.0.0.1:11435", "model": plan["model"], **plan["ollama"]})
    identity = client.inspect()
    require(identity["digest"] == plan["model_digest"], "Ollama digest differs")
    try:
        for i, (sample, arm, cards, messages, schema) in enumerate(decks(plan, model, cohort), 1):
            path = directory / sample["sha256"] / arm
            if (path / "events.jsonl").is_file():
                continue  # Restart only the requests that have never been attempted.
            if path.is_dir():
                path.rmdir()  # Empty directory left before the first event and HTTP request.
            journal = Journal(path)
            record_model_request(journal, step=1, messages=messages, schema=schema, evidence=cards,
                                 phase="ember_capa", cohort=digest(cohort), model=identity["digest"],
                                 ollama=identity["ollama_version"], settings=plan["ollama"], arm=arm,
                                 sample_sha256=sample["sha256"])
            start = time.perf_counter()
            try:
                _, metrics = client.chat(messages, schema)
            except TransportError as exc:
                journal.append("transport_error", error=str(exc), latency_s=time.perf_counter() - start)
            else:
                journal.append("answer", **metrics)
            print(i, sample["sha256"][:12], arm, flush=True)
    finally:
        client.unload()


def collect(plan, model, cohort, directory):
    attempts = []
    for sample, arm, cards, messages, schema in decks(plan, model, cohort):
        log = directory / sample["sha256"] / arm / "events.jsonl"
        raw = log.read_bytes()
        events = list(verified_entries(raw.splitlines()))
        require(1 <= len(events) <= 2, "Expected exactly one attempted call")
        first = events[0]
        for k, v in {"event": "model_request", "cohort": digest(cohort), "sample_sha256": sample["sha256"],
                     "arm": arm, "model": plan["model_digest"], "settings": plan["ollama"], "messages": messages,
                     "schema": schema, "evidence": cards}.items():
            require(first[k] == v, f"Private request differs in {k}")
        item = {"sha256": sample["sha256"], "arm": arm, "messages_sha256": digest(messages),
                "schema_sha256": digest(schema), "journal_sha256": sha256(raw).hexdigest(),
                "requested_at": first["timestamp"], "ollama_version": first["ollama"]}
        if len(events) == 1:
            item.update(status="no_response")
        else:
            last = events[1]
            require(last["event"] in {"transport_error", "answer"}, "Unexpected terminal event")
            item.update(status=last["event"], latency_s=last["latency_s"])
            if last["event"] == "answer":
                for k in ("raw_response", "prompt_tokens", "completion_tokens", "done_reason", "done", "served_model"):
                    item[k] = last[k]
            else:
                item["error"] = last["error"]
        attempts.append(item)
    receipt = {"cohort_sha256": digest(cohort), "model_digest": plan["model_digest"], "attempts": attempts}
    if "study" in plan:
        receipt["study"] = plan["study"]
    return receipt


def decision(attempt, schema, label, model):
    if attempt["status"] != "answer":
        return {"outcome": "no_response", "verdict": None, "citations": []}
    if attempt.get("done") is not True or attempt.get("served_model") != model:
        return {"outcome": "invalid", "verdict": None, "citations": []}
    try:
        result = json.loads(attempt["raw_response"])
    except ValueError:
        result = None
    if not Draft202012Validator(schema).is_valid(result):
        return {"outcome": "invalid", "verdict": None, "citations": []}
    verdict, refs = result["verdict"], result["citations"]
    if verdict in ("suspicious", "inconclusive"):
        outcome = "abstained"
    elif not refs:
        outcome = "uncited"
    elif verdict == label:
        outcome = "correct"
    else:
        outcome = "wrong"
    return {"outcome": outcome, **result}


def score(receipt):
    plan, model, cohort = materials(receipt.get("study", "first"))
    require(receipt["cohort_sha256"] == digest(cohort) and receipt["model_digest"] == plan["model_digest"],
            "Evidence belongs to a different experiment")
    cases = {}
    counts = {arm: Counter() for arm in ("source", "ranked")}
    for attempt, (s, arm, cards, messages, schema) in zip(receipt["attempts"], decks(plan, model, cohort), strict=True):
        require(attempt["sha256"] == s["sha256"] and attempt["arm"] == arm and
                attempt["messages_sha256"] == digest(messages) and attempt["schema_sha256"] == digest(schema) and
                attempt["status"] in ("answer", "transport_error", "no_response"), "Input or first attempt differs")
        result = decision(attempt, schema, s["label"], plan["model"])
        count = counts[arm]
        count[result["outcome"]] += 1
        count["total"] += 1
        count["cited"] += bool(result["citations"])
        count["correct_" + s["label"]] += result["outcome"] == "correct"
        count["classified_as_other_class"] += result["verdict"] in ("malicious", "benign") and result["verdict"] != s["label"]
        if isinstance(attempt.get("latency_s"), (int, float)):
            count["measured_calls"] += 1
            count["seconds"] += attempt["latency_s"]
        for key in ("prompt_tokens", "completion_tokens"):
            if isinstance(attempt.get(key), int):
                count[key] += attempt[key]
                count[key + "_measurements"] += 1
        case = cases.setdefault(s["sha256"], {k: s[k] for k in ("sha256", "label", "member", "physical_line", "week")})
        if "locations" in s:
            case.update(locations=s["locations"], source_rows=s["source_rows"])
        case[arm] = {**result, "cards": cards, "raw_response": attempt.get("raw_response"),
                     "latency_s": attempt.get("latency_s")}
    paired = Counter()
    for case in cases.values():
        source, ranked = case["source"], case["ranked"]
        paired["changed_card_order_or_selection"] += source["cards"] != ranked["cards"]
        paired["gained"] += ranked["outcome"] == "correct" and source["outcome"] != "correct"
        paired["lost"] += source["outcome"] == "correct" and ranked["outcome"] != "correct"
    return {"counts": counts, "paired": paired, "cases": list(cases.values()), "training_files": model["counts"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="send each new request once to local Ollama")
    parser.add_argument("--collect", action="store_true", help="publish or verify the local first attempts")
    parser.add_argument("--repeat", metavar="NAME", help="keep a replication in its own local directory")
    parser.add_argument("--merged", action="store_true", help="use reconciled source rows and the second cohort")
    args = parser.parse_args()
    directory, receipt = PRIVATE, PUBLIC
    study = "merged" if args.merged else "first"
    if args.merged:
        directory, receipt = PRIVATE.parent / "merged-first-attempts", MERGED_PUBLIC
    if args.repeat:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,47}", args.repeat):
            parser.error("Use a short lowercase name for the replication")
        directory = PRIVATE.parent / "replications" / study / args.repeat
        receipt = directory / "receipt.json"
    if args.run and not args.repeat and receipt.exists() and not directory.is_dir():
        parser.error("Use --repeat NAME to keep new results separate from the published run")
    with exclusive_study(directory) if args.run or args.collect else nullcontext():
        if args.run:
            run(*materials(study), directory)
        if args.collect:
            measured = collect(*materials(study), directory)
            score(measured)
            if not receipt.exists():
                dump_json(receipt, measured)
            require(measured == json.loads(receipt.read_bytes()), "Private journals differ from recorded attempts")
    if receipt.exists() or not args.run:
        report = score(json.loads(receipt.read_bytes()))
        print(json.dumps({k: v for k, v in report.items() if k != "cases"}, ensure_ascii=False, indent=2))
