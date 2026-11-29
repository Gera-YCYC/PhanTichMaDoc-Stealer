"""Recompute the verdict stage from exact recorded Qwen exchanges and VM evidence."""

import argparse
import itertools
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from eval.credential_read_study import (
    EXPLICIT,
    TRIALS,
    digest,
    exchange,
    read,
    replay,
    require,
    source,
)
from lab_web.cases import records_for
from stealer_agent.collection_basis import PHASE
from stealer_agent.evidence_cards import finalize_claims
from stealer_agent.journal import Journal, dump_json
from stealer_agent.send_recovery import recover
from stealer_agent.verdict_support import SUPPORT_KEYS

PUBLIC = EXPLICIT.with_name("credential-verdict-replay.json")


def rebuild():
    study = read(EXPLICIT)
    folder = TRIALS / study["trial"]
    require(replay(folder) == study, "Private trial and published summary differ")
    trial = list(map(json.loads, (folder / "events.jsonl").read_bytes().splitlines()))
    run = study["synthesis"]["run"]
    report, _, parent, origin = source(run)
    records = records_for(run)
    sample = report["sample_sha256"]
    available = {}
    for events, checksum, phases in (
        (parent, origin, {"verdict_role_evidence": "verdict_role_evidence"}),
        (
            trial,
            study["trial_journal_sha256"],
            {"later_options": PHASE, "synthesis": "card_verdict"},
        ),
    ):
        for ask, reply in itertools.pairwise(events):
            if ask["event"] != "model_request" or ask.get("phase") not in phases:
                continue
            key = digest(
                [phases[ask["phase"]], ask["messages"], ask["schema"], ask["evidence"]]
            )
            require(key not in available, "Ambiguous source exchange")
            available[key] = (ask, reply, checksum)

    used = []

    def recorded(messages, schema, phase, exposure):
        key = digest([phase, messages, schema, exposure])
        require(key in available, f"No exact recorded response for {phase}")
        ask, reply, checksum = available.pop(key)
        answer, _ = exchange(ask, reply, ask["phase"], messages, schema)
        used.append(
            {
                "phase": phase,
                "journal_sha256": checksum,
                "request_sequence": ask["sequence"],
                "response_sequence": reply["sequence"],
                "input_sha256": key,
            }
        )
        return answer

    selected = {
        e["fact_id"]: e["claim_id"]
        for e in parent
        if e["event"] == "operation_review_decision" and e["selected"]
    }
    prior = report["analysis"]
    with TemporaryDirectory() as temp:
        log = Journal(Path(temp) / "replay")
        _, result = finalize_claims(
            records,
            sample,
            prior["claims"],
            prior["claims"],
            [],
            recorded,
            log,
            review_roles=True,
            send_candidates=selected,
        )
    require(
        result["claims"] == prior["claims"] and not result["rejected_claims"],
        "Different starting claims",
    )
    recovery = recover(result, records, sample, selected)
    return {
        "scope": "Retrospective verdict stage on retained claims, with exact archived Qwen replies. No new VM or model calls.",
        "run": run,
        "journal_sha256": origin,
        "trial_journal_sha256": study["trial_journal_sha256"],
        "old_roles": prior["verdict_support"],
        "old_final_citations": prior["verdict_claim_ids"],
        "old_verdict": prior["verdict"],
        "replayed_roles": result["verdict_support"],
        "replayed_citations": result["verdict_claim_ids"],
        "replayed_verdict": result["verdict"],
        "recovered_sends": [
            r["claim"] for r in recovery["sites"] if r["status"] == "recovered"
        ],
        "checked_role_proposals": len(result["role_checks"]),
        "used": used,
    }


def verify(data, study):
    s = study["synthesis"]
    parent = read(PUBLIC.parent / f"web-{s['run']}.json")
    require(
        data["run"] == s["run"]
        and data["journal_sha256"] == parent["journal_sha256"]
        and data["trial_journal_sha256"] == study["trial_journal_sha256"]
        and data["old_roles"] == parent["support_after_recovery"]
        and data["old_verdict"] == parent["verdict"]
        and data["old_final_citations"] == s["old_final_citations"],
        "Different replay inputs",
    )
    sources = {
        PHASE: data["trial_journal_sha256"],
        "card_verdict": data["trial_journal_sha256"],
        "verdict_role_evidence": data["journal_sha256"],
    }
    require(
        [u["phase"] for u in data["used"][:2]] == [PHASE, "card_verdict"]
        and all(u["phase"] == "verdict_role_evidence" for u in data["used"][2:]),
        "Different replay phases",
    )
    require(
        all(
            u["journal_sha256"] == sources[u["phase"]]
            and u["response_sequence"] == u["request_sequence"] + 1
            for u in data["used"]
        ),
        "Unbound model exchange",
    )
    require(
        data["replayed_citations"]
        == list(dict.fromkeys(s["reserved_citations"] + data["recovered_sends"]))
        and all(
            set(data["replayed_roles"][k]) <= set(data["replayed_citations"])
            for k in SUPPORT_KEYS
        )
        and (
            all(data["replayed_roles"][k] for k in SUPPORT_KEYS)
            or data["replayed_verdict"] != "malicious"
        ),
        "Invalid verdict support",
    )
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--build", action="store_true")
    modes.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    data = verify(rebuild() if args.build else read(PUBLIC), read(EXPLICIT))
    if args.build:
        dump_json(PUBLIC, data)
    if args.verify_private:
        require(rebuild() == data, "Verdict replay differs from the published result")
    print(
        data["run"], data["replayed_roles"], data["replayed_verdict"], len(data["used"])
    )
