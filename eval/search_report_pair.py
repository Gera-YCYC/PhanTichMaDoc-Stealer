"""Compare complete Mercurial reports from the two web launches with matching settings."""
import argparse
from hashlib import sha256

from eval.score_public_batch import metrics
from eval.search_diversity import EVIDENCE, ROOT, profile_path, read, require
from lab_web.cases import RUN
from scripts.report_experiment_receipt import config_digest
from stealer_agent.journal import dump_json
from eval.web_report_exposure import events


PAIR = EVIDENCE / "search-diversity-reports.json"
MODES = ("ranked", "fresh")


def compare(pair, *, private=False):
    profile_file = profile_path("mercurial")
    profile = read(profile_file)
    profile_hash = sha256(profile_file.read_bytes()).hexdigest()
    rows = []
    require(set(pair["runs"]) == set(MODES) and len(set(pair["runs"].values())) == 2,
            "Expected two distinct web launches")
    require("fresh_context" not in pair["settings"] and "expected_sample_sha256" not in pair["settings"],
            "Sample identity and experimental switch must be checked separately")
    for mode in MODES:
        run = pair["runs"][mode]
        require(RUN.fullmatch(run), "Invalid run ID")
        web = read(EVIDENCE / f"web-{run}.json")
        grade = read(EVIDENCE / f"transfer-live-{run}.json")
        require(grade["run"] == web["run"] == run and grade["journal_sha256"] == web["journal_sha256"]
                and grade["source_profile_sha256"] == profile_hash and not grade["unmatched"]
                and grade["verdict"] == web["verdict"] and grade["accepted"] == web["accepted_claims"],
                "Grades and web clicks must refer to the same completed report")
        require(web["sha256"] == profile["sample_sha256"] and web["model_digest"] == pair["model_digest"]
                and web["source_manifest_sha256"] == pair["source_manifest_sha256"]
                and web["displayed_edges_match_terminal"], "Sample, model, agent or map changed")
        settings = dict(pair["settings"])
        if mode == "fresh":
            settings["fresh_context"] = True
        require(web["config_sha256_excluding_sample"] == config_digest(settings)
                and ("fresh_context" in web) == (mode == "fresh"), "Configuration differs beyond the switch")
        if private:
            path = ROOT / "runs" / run / "events.jsonl"
            require(sha256(path.read_bytes()).hexdigest() == web["journal_sha256"], "Different journal")
            started, = (e for e in events(run) if e["event"] == "run_started")
            require(started["config"] == dict(settings, expected_sample_sha256=web["sha256"]),
                    "Run settings or selected sample differ from the recorded pair")
        score = grade["graded_score"]
        require(score == metrics(score) and score["correct"] + score["missed"] == len(profile["units"]),
                "Precision, recall, F1 or reference denominator differs")
        rows.append({"mode": mode, "run": run, "score": score, "claims": grade["accepted"],
                     "verdict": grade["verdict"], "metrics": web["metrics"],
                     "supported": [e["id"] for e in web["terminal_edges"] if e["status"] == "supported"],
                     "edges": len(web["terminal_edges"]), "yara_matched": any(r["matched"] for r in web["yara"])})
    return rows


def collect(ranked, fresh):
    # Build from public configuration and known runtime flags. Check against the private
    # journal before exporting so workstation settings and secrets cannot enter this file.
    config = read(ROOT / "config/host.web.example.json")
    del config["token_env"]
    config.update(evidence_kind="real-public-malware-local-slm-vm", live_progress=True,
                  neutral_sample_id=True, require_course_model=True)
    web = read(EVIDENCE / f"web-{ranked}.json")
    pair = {"runs": {"ranked": ranked, "fresh": fresh}, "settings": config,
            "model_digest": web["model_digest"], "source_manifest_sha256": web["source_manifest_sha256"]}
    compare(pair, private=True)
    dump_json(PAIR, pair)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", nargs=2, metavar=("RANKED_RUN", "FRESH_RUN"))
    parser.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    if args.collect:
        collect(*args.collect)
    for row in compare(read(PAIR), private=args.verify_private):
        print(row["mode"], row["run"], row["score"], row["verdict"])
