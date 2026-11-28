"""Find retained and rejected candidates citing every reference row of a missed unit."""
import argparse
from hashlib import sha256

from eval.search_diversity import EVIDENCE, PUBLIC, ROOT, expand, profile_path, ranges, read, require
from eval.web_report_exposure import events, reconstruct, source_id
from stealer_agent.journal import dump_json


OUT = EVIDENCE / "omission-citations.json"


def collect():
    result = {}
    for branch, case in read(PUBLIC)["cases"].items():
        journal = events(case["run"])
        log = ROOT / "runs" / case["run"] / "events.jsonl"
        digest = sha256(log.read_bytes()).hexdigest()
        require(case["parent_journal_sha256"] == digest and journal[-1]["event"] == "run_finished",
                "Expected the same completed report")
        report = journal[-1]["result"]["analysis"]
        eid = source_id(read(profile_path(branch)), journal)
        lines = reconstruct(journal)[eid]["line_map"]
        candidates = []
        for kept, claims in [(True, report["claims"]), (False, [r["claim"] for r in report["rejected_claims"]])]:
            for claim in claims:
                cited = set()
                for ref in claim["evidence"]:
                    if ref["evidence_id"] != eid:
                        continue
                    span = range(ref["line"], ref["end_line"] + 1)
                    require(ref["quote"] == "\n".join(lines[n] for n in span), "Changed source quote")
                    cited.update(span)
                candidates.append({"id":claim["id"], "kind":claim["kind"], "retained":kept, "rows":ranges(cited)})
        result[branch] = {"run":case["run"], "journal_sha256":digest, "candidates":candidates}
    return result


def summarize(study, candidates):
    require(set(candidates) == set(study["cases"]), "Incomplete sample set")
    result = {}
    for branch, case in study["cases"].items():
        source = candidates[branch]
        require(source["run"] == case["run"] and source["journal_sha256"] == case["parent_journal_sha256"],
                "Different run")
        public = read(EVIDENCE / f"web-{case['run']}.json")
        items = source["candidates"]
        require(sum(row["retained"] for row in items) == public["accepted_claims"]
                and len({row["id"] for row in items}) == len(items), "Missing or duplicate claims")
        path = profile_path(branch)
        require(sha256(path.read_bytes()).hexdigest() == case["profile_sha256"],
                "Reference propositions or rows have changed")
        profile = read(path)
        units = {u["id"]:u for u in profile["units"]}
        rows = []
        for unit in case["units"]:
            if unit["state"] != "one_prompt":
                continue
            target = expand(unit["required"])
            ref = units[unit["id"]]
            matches = [{"id":c["id"], "retained":c["retained"]} for c in items
                       if c["kind"] == ref["kind"] and target <= expand(c["rows"])]
            rows.append({"unit":unit["id"], "proposition":ref["proposition"],
                         "required":unit["required"], "matches":matches})
        result[branch] = {"run":source["run"], "units":rows}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    if args.collect:
        records = collect()
        summarize(read(PUBLIC), records)
        dump_json(OUT, records)
    records = read(OUT)
    if args.verify_private:
        require(records == collect(), "Candidate sources differ from the run journals")
    for name, sample in summarize(read(PUBLIC), records).items():
        print(name, len(sample["units"]), "missed in report,",
              sum(bool(u["matches"]) for u in sample["units"]), "have a same-kind candidate with all rows")
