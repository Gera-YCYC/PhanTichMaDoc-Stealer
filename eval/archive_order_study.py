"""Compare nine local Qwen answers with the same archive-helper observations."""

import argparse
import json
from hashlib import sha256

from jsonschema import Draft202012Validator

from lab_web.cases import ROOT, case, directory, read
from stealer_agent.journal import canonical, dump_json, verified_entries


RUN = "20261128T144150_b8974286"
BASE = ROOT / "deliverables/real-demo-evidence"
PUBLIC = BASE / "archive-order-questions.json"
GROUPS = {
    "digest_yes_no": ["q_acd1fd5f32e7", "q_dc48ac87c32d", "q_b6334e047bc0"],
    "symbol_yes_no": ["q_6dde0f7ca113", "q_9432f33ef262", "q_751c114aa813"],
    "symbol_citation": ["q_2f6470b16b2f", "q_377cc8d3a8f6", "q_10f74613588f"],
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def collect():
    parent = read(BASE / f"web-{RUN}.json")
    folder = directory(RUN)
    require(sha256((folder / "events.jsonl").read_bytes()).hexdigest() == parent["journal_sha256"],
            "Parent investigation differs")
    view = case(RUN)
    check = view["archive_cleanup_review"]
    data = {"run": RUN, "sha256": parent["sha256"], "journal_sha256": parent["journal_sha256"],
            "model_digest": parent["model_digest"], "check": check, "groups": {}}
    for group, ids in GROUPS.items():
        attempts = []
        for qid in ids:
            contents = (folder / "questions" / qid / "events.jsonl").read_bytes()
            events = list(verified_entries(contents.splitlines()))
            first, *_, last = events
            require((first["event"], first["run"], first["sample_sha256"], first["model"]) ==
                    ("question", RUN, data["sha256"], data["model_digest"]), "Question identity differs")
            require(last["event"] == "answered" and last["answer"]["topic"] == "archive_cleanup"
                    and last["answer"]["search"] is None and last["answer"]["refs"] == check["refs"],
                    "Answer is missing or cites a different source")
            req, reply = [e for e in events if e.get("phase") == "qa_archive_order"]
            require(req["event"] == "model_request" and reply["event"] == "model_response"
                    and req["sequence"] + 1 == reply["sequence"] and req["step"] == reply["step"]
                    and req["evidence"] == [], "Model events do not form the recorded pair")
            packet = {"messages": req["messages"], "schema": req["schema"]}
            group_data = data["groups"].setdefault(group, {**packet, "attempts": attempts})
            require(all(packet[k] == group_data[k] for k in packet), "Prompt changed within repetitions")
            require(all(sha256(canonical(req[k])).hexdigest() == req[k + "_sha256"] for k in packet),
                    "Model request fingerprints differ")
            decision = last["answer"]["cleanup_decision"]
            require(reply["action"] == decision["model_answer"], "Answer differs from model response")
            attempts.append({"question_id": qid, "journal_sha256": sha256(contents).hexdigest(),
                             "raw_response": reply["metrics"]["raw_response"], "agreed": decision["agreed"],
                             "prompt_tokens": reply["metrics"]["prompt_tokens"],
                             "completion_tokens": reply["metrics"]["completion_tokens"]})
    return data


def score(data):
    parent = read(BASE / f"web-{RUN}.json")
    require(all(data[k] == parent[k] for k in ("run", "sha256", "journal_sha256", "model_digest")),
            "Published case identity differs")
    check = data["check"]
    require(check["origin"] == "journal_replay" and check["method"] == "archive-cleanup-order/1"
            and check["in_try"] and [r["line"] for r in check["refs"]] == [276, 279, 281, 282]
            and check["archive_line"] == 279 and check["remove_line"] == 282, "Wrong source locations")
    edge = next(e for e in parent["terminal_edges"] if e["id"] == "write-archive")
    require(edge["status"] == "partial" and all(any(r["output_sha256"] == span[2]
            for span in edge["path_check"]["spans"]) for r in check["refs"]), "Wrong terminal source")
    require(set(data["groups"]) == set(GROUPS), "Wrong comparisons")
    results = {}
    for name, ids in GROUPS.items():
        group = data["groups"][name]
        features = json.loads(group["messages"][1]["content"])
        archive, remove = features["operations"]
        require(features["source"] == "static Python syntax" and features["function_line"] == 276
                and (archive["line"], remove["line"], archive["call"], remove["call"]) ==
                (279, 282, "shutil.make_archive", "os.remove"), "Model saw different operations")
        operand = check["archive_operand_sha256"] if name == "digest_yes_no" else "expr_1"
        require(check["archive_operand_sha256"] == check["remove_operand_sha256"]
                and archive["root_dir_operand_id"] == remove["path_operand_id"] == operand,
                "Operand projection differs")
        attempts = group["attempts"]
        require([a["question_id"] for a in attempts] == ids, "Missing repetition")
        matched = []
        for attempt in attempts:
            result = json.loads(attempt["raw_response"])
            Draft202012Validator(group["schema"]).validate(result)
            fields = (result["order_of_remove"] == "after_archive", result["remove_operand"] == "same_expression",
                      result["member_content_evidence_line"] is None if name == "symbol_citation"
                      else result["member_bytes_verified"] == "no")
            require(all(fields) == attempt["agreed"], "Decision differs from source comparison")
            matched.append((*fields, all(fields)))
        results[name] = tuple(map(sum, zip(*matched)))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    if args.collect or args.verify_private:
        measured = collect()
        score(measured)
        if args.collect and not PUBLIC.exists():
            dump_json(PUBLIC, measured)
        require(measured == read(PUBLIC), "Published results differ from private questions")
    for group, counts in score(read(PUBLIC)).items():
        print(group, "order / operand / content / all correct:", counts, "out of", len(GROUPS[group]))
