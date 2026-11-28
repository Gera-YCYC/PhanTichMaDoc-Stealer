"""Score an actual supplemental report while preserving the entire original report and its errors."""
import argparse
from hashlib import sha256

from eval.omission_citations import OUT as CITATIONS
from eval.reader_origin_study import OUT as TRIAL, PLAN, digest, source_entries, summarize
from eval.score_public_batch import metrics
from eval.search_diversity import PUBLIC as COVERAGE, require
from eval.transfer_live_audit import check as audit_run
from eval.web_report_exposure import events
from eval.web_report_quality import EVIDENCE, ROOT, dotnet_profiles, read
from stealer_agent.journal import dump_json
from stealer_agent.operation_assertions import render

OUT = EVIDENCE / "reader-origin-appendix.json"
LABELS = ROOT / "eval/adjudications/reader-origin-appendix.json"


def collect(study):
    sample = study["samples"]["gomorrah"]
    run = sample["run"]
    entries, facts, source = source_entries(run)
    decisions = {e["fact_id"]:e["claim_id"] for e in events(run) if e["event"] == "operation_review_decision"}
    result = []
    before = read(EVIDENCE / f"transfer-live-{run}.json")
    details = audit_run(run, before["interaction"], include_coverage=True)
    covered = details.pop("covered_units")
    require(details == before, "Original grades changed")
    for entry, site in zip(entries, sample["sites"], strict=True):
        fid = site["fact"]
        if not site["origin"] or fid not in sample["arms"]["context"]["selected"]:
            continue
        fact = facts[fid]
        require(fid == entry["fact_id"] and site["refs_sha256"] == digest(entry["evidence"]), "Different source")
        result.append({"id":f"R{len(result)+1}", "parent_claim":decisions.get(fid),
                       "fact":fid, "lines":site["lines"], "refs_sha256":site["refs_sha256"],
                       "table":fact["inputs"]["table"], "field":fact["inputs"]["column"],
                       "origin":site["origin"], "statement":render({**fact, "reader_origin":site["origin"]})})
    appendix = {"run":run, "journal_sha256":source["journal_sha256"], "review_sha256":study["journal_sha256"],
                "baseline_covered":covered,"claims":result}
    clicks = ROOT / "evidence/local/reader-origin-screens.json"
    if clicks.is_file():
        appendix["browser"] = read(clicks)
    return appendix


def score(appendix, study):
    sample = study["samples"]["gomorrah"]
    run = sample["run"]
    require(run == appendix["run"] == read(PLAN)["baseline_run"] and study["journal_sha256"] == appendix["review_sha256"]
            and sample["journal_sha256"] == appendix["journal_sha256"], "Appendix belongs to another run")
    grade = read(EVIDENCE / f"transfer-live-{run}.json")
    base = grade["graded_score"]
    profile_path = dotnet_profiles()["gomorrah"][1]
    require(not grade["unmatched"] and grade["source_profile_sha256"] == sha256(profile_path.read_bytes()).hexdigest(),
            "Requires a complete baseline grade on the same profile")
    source_profile = read(profile_path)
    profile = {u["id"]:u for u in source_profile["units"]}
    parent = read(COVERAGE)["cases"]["gomorrah"]
    covered = {u["id"] for u in parent["units"] if u["state"] == "retained"}
    require(grade["journal_sha256"] == parent["parent_journal_sha256"] == appendix["journal_sha256"]
            and covered == set(appendix["baseline_covered"]) and len(covered) == base["correct"], "Unverified baseline")
    sites = {s["fact"]:s for s in sample["sites"] if s["origin"] and s["fact"] in sample["arms"]["context"]["selected"]}
    claims = appendix["claims"]
    if "browser" in appendix:
        output = next(r["output_sha256"] for r in source_profile["source_references"]
                      if isinstance(r, dict) and "output_sha256" in r)
        opened = [{"id":c["id"], "parent_claim":c["parent_claim"], "lines":c["lines"],
                   "output_sha256":[output] * len(c["lines"])} for c in claims]
        require(appendix["browser"] == {"run":run, "screens":[{"width":w,"opened":opened} for w in (390,1360)],
                                        "errors":[], "external":[]}, "Browser links differ from the ILSpy source")
    require(len(claims) == len(sites) and {c["fact"] for c in claims} == set(sites), "Omitted enriched proposition")
    labels = {c["line"]:c for c in read(LABELS)["claims"]}
    old_claims = {c["id"]:c for c in read(CITATIONS)["gomorrah"]["candidates"] if c["retained"]}
    matched = set()
    for c in claims:
        site = sites[c["fact"]]
        require(c["origin"] == site["origin"] and c["refs_sha256"] == site["refs_sha256"] and c["lines"] == site["lines"],
                "Different source attribution")
        label = labels[c["lines"][-1]]
        require(c["table"] == "logins" and c["field"] == label["field"]
                and c["origin"] == {"product":label["product"], "store":read(PLAN)["expected_store"]}, "Unknown proposition")
        expected = render({"operation":"reader_named_field", "api":"local.ReadTable/GetValue",
                           "inputs":{"table":c["table"], "column":c["field"]},
                           "result":{"meaning":"static_named_argument"}, "reader_origin":c["origin"]})
        require(c["statement"] == expected, "Changed printed proposition")
        parent_claim = old_claims[c["parent_claim"]]
        require(parent_claim["kind"] == "behavior" and all(any(a <= n <= b for a,b in parent_claim["rows"])
                for n in c["lines"]), "Parent claim does not cite the reader")
        for uid in label["units"]:
            require(all(set(range(r["line"],r["end_line"]+1)) <= set(c["lines"])
                        for r in profile[uid]["source_references"]), "Missing reference rows")
        matched.update(label["units"])
    after = covered | matched
    combined = metrics(dict(correct=len(after), missed=len(profile)-len(after),
                            incorrect=base["incorrect"], unsupported=base["unsupported"]))
    return {"run":run, "claims":claims, "new_units":sorted(after-covered), "before":base,
            "combined":combined, "verdict":grade["verdict"], "review":summarize(study)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    trial = read(TRIAL)
    if args.collect:
        a = collect(trial)
        score(a, trial)
        dump_json(OUT, a)
    a = read(OUT)
    if args.verify_private:
        require(collect(trial) == a, "Appendix differs from the source report")
    grades = score(a, trial)
    print(grades["new_units"], grades["combined"])
