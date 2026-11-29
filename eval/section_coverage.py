"""Compare equal-byte source projections using only rows already returned by VM tools."""
import argparse
from hashlib import sha256
import json
from itertools import groupby

from eval.card_coverage import active
from eval.web_report_exposure import events, required_rows, request_windows, source_id
from eval.web_report_quality import EVIDENCE, PROFILE, ROOT, dotnet_profiles, read, reports
from scripts.replay_card_report import reconstruct
from stealer_agent.journal import canonical, dump_json
from stealer_agent.narrow_review import numbered
from eval.section_projection import call_names, lexical_anchors, pack, positions, prepare, refs_of, section

OUT = EVIDENCE / "source-section-coverage.json"
RUNS = {"python":("20261128T021511_bec5b2e5", PROFILE), **dotnet_profiles()}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def contiguous_ranges(lines):
    result = []
    for _, group in groupby(enumerate(sorted(lines)), lambda pair:pair[1]-pair[0]):
        group_lines = [n for _, n in group]
        result.append([group_lines[0],group_lines[-1]])
    return result


def project(run, mode):
    journal = events(run)
    receipt = read(EVIDENCE/f"web-{run}.json")
    require(sha256((ROOT/"runs"/run/"events.jsonl").read_bytes()).hexdigest() == receipt["journal_sha256"],
            "Different parent journal")
    cutoff = next(i for i,e in enumerate(journal) if e["event"] == "evidence_cards_selected")
    records = reconstruct(journal[:cutoff])
    cards = [c for c in journal[cutoff]["cards"] if active(c)]
    requests = [e for e in journal if e["event"] == "model_request" and e["phase"] == "card_generate"]
    covered, vocabulary, anchors = {}, {}, {}
    for c in cards:
        eid = c["reference"]["evidence_id"]
        rows = positions(refs_of(c))
        require(c["sample_sha256"] == records[eid]["sample_sha256"] == receipt["sha256"], "Different sample")
        covered.setdefault(eid,set()).update(rows)
        words = vocabulary.setdefault(eid,set())
        if mode == "lexical":
            for n in rows:
                words.update(call_names(records[eid]["line_map"][n]))
        else:
            words.update(f["operation"] for f in c.get("operations", []))
    for eid in covered:
        record = records[eid]
        anchors[eid] = lexical_anchors(record) if mode == "lexical" else prepare(record, record["sample_sha256"])
    selections = []
    for c, req in zip(cards, requests, strict=True):
        eid = c["reference"]["evidence_id"]
        record = records[eid]
        original = req["messages"][-1]["content"]
        payload = json.loads(original)
        rr = refs_of(c)
        require(sha256(canonical(req["messages"])).hexdigest() == req["messages_sha256"]
                and payload["card_id"] == c["card_id"] and payload["code"] == numbered(rr), "Changed authoring request")
        content, extra = pack(c, record, original, anchors[eid], covered[eid], vocabulary[eid]) if mode != "original" else (original,None)
        new = json.loads(content)
        if extra:
            require(new["code"] == [section(r) for r in rr] and new["extra_excerpt"] == section(extra),
                    "Projected source mismatch")
            if mode == "lexical":
                for n in positions([extra]):
                    vocabulary[eid].update(call_names(record["line_map"][n]))
        require(len(content.encode()) <= len(original.encode()), "Increased per-request byte budget")
        selections.append((c,req,content,extra))
    return journal, records, selections


def collect():
    historical = {}
    for run in ("20261127T211223_9602dfdd","20261127T230331_8bd30a1f"):
        historical.update(reconstruct(events(run)))
    result = {}
    for sample,(run,path) in RUNS.items():
        # All arms select source before opening reference answers.
        selections = {mode:project(run, mode) for mode in ("original","observed_anchors","lexical")}
        profile = read(path)
        journal, records, _ = selections["original"]
        eid = source_id(profile,journal)
        needed = {u["id"]:required_rows(u,records[eid],profile,historical if sample == "python" else None)
                  for u in profile["units"]}
        graded = next(r for r in reports(sample=sample) if r["run"] == run)
        target = sorted(r["id"] for r in graded["missed"] if r["category"] == "retrieved_but_not_in_requests")
        authoring = request_windows(journal,eid,records[eid]["line_map"])
        previous = set().union(*authoring)
        gaps = {uid:sorted(needed[uid]-previous) for uid in target}
        require(all(gaps.values()), "Expected observed rows absent from the original requests")
        result[sample] = {"run":run, "profile_sha256":sha256(path.read_bytes()).hexdigest(),
                          "journal_sha256":sha256((ROOT/"runs"/run/"events.jsonl").read_bytes()).hexdigest(),
                          "source_sha256":records[eid]["output_sha256"], "evidence_id":eid,
                          "authoring_ranges":contiguous_ranges(previous),
                          "missing_in_requests":target, "missing_lines":gaps, "arms":{}}
        for mode,(_,_,selection) in selections.items():
            windows, slots = [], []
            for card,req,content,extra in selection:
                ranges = refs_of(card) + ([extra] if extra else [])
                windows.append(positions([r for r in ranges if r["evidence_id"] == eid]))
                slots.append({"id":card["card_id"],"original_request":req["messages_sha256"],
                              "input_sha256":sha256(content.encode()).hexdigest(),"user_bytes":len(content.encode()),
                              "extra":[extra["line"],extra["end_line"]] if extra else None,
                              "output_sha256":records[card["reference"]["evidence_id"]]["output_sha256"]})
            new_rows = set().union(*windows)-previous
            result[sample]["arms"][mode] = {"slots":slots,"newly_exposed_target_lines":
                {uid:sorted(new_rows.intersection(ns)) for uid,ns in gaps.items() if new_rows.intersection(ns)},
                "in_one_request":sorted(
                k for k,ns in needed.items() if any(ns <= w for w in windows))}
    return result


def summarize(data):
    results = {}
    baseline_rows = read(EVIDENCE/"web-card-coverage.json")["results"]
    require(data.keys() == RUNS.keys(), "Different cohort")
    for sample,(run,path) in RUNS.items():
        row = data[sample]
        profile = read(path)
        needed = {u["id"]:{n for ref in u["source_references"] for n in range(ref["line"],ref["end_line"]+1)}
                  for u in profile["units"]}
        baseline = next(r for r in baseline_rows if r["run"] == run)["baseline"]
        all_original = {n for card in baseline["card_ranges"] for eid,a,b in card for n in range(a,b+1)}
        require(all(eid == row["evidence_id"] for card in baseline["card_ranges"] for eid,_,_ in card),
                "Mixed source in benchmark")
        authoring = {n for a,b in row["authoring_ranges"] for n in range(a,b+1)}
        require(all_original <= authoring, "Missing original authored rows")
        proof = read(EVIDENCE/f"web-{run}.json")
        require(row["run"] == run and row["journal_sha256"] == proof["journal_sha256"]
                and row["profile_sha256"] == sha256(path.read_bytes()).hexdigest(), "Changed source identity")
        expected_targets = sorted(r["id"] for r in next(r for r in reports(sample=sample) if r["run"] == run)["missed"]
                                  if r["category"] == "retrieved_but_not_in_requests")
        require(row["missing_in_requests"] == expected_targets == sorted(row["missing_lines"]),
                "Different omission denominator")
        require(row["missing_lines"] == {uid:sorted(needed[uid]-authoring) for uid in expected_targets}
                and all(row["missing_lines"].values()), "Inconsistent missing lines")
        arms = row["arms"]
        original = arms["original"]
        require(set(arms) == {"original","observed_anchors","lexical"}
                and original["in_one_request"] == sorted(baseline["in_one_card"]), "Changed original coverage")
        results[sample] = {}
        for mode, arm in arms.items():
            gain = set(arm["in_one_request"]) - set(original["in_one_request"])
            require(set(original["in_one_request"]) <= set(arm["in_one_request"]), "Lost baseline coverage")
            windows, added = [], set()
            for old,s,refs in zip(original["slots"],arm["slots"],baseline["card_ranges"],strict=True):
                require((s["id"],s["original_request"],s["output_sha256"]) == (old["id"],old["original_request"],old["output_sha256"])
                        and s["output_sha256"] == row["source_sha256"] and 0 < s["user_bytes"] <= old["user_bytes"],
                        "Different slot, output or byte ceiling")
                window = {n for _,a,b in refs for n in range(a,b+1)}
                if s["extra"] is not None:
                    a,b = s["extra"]
                    require(mode != "original" and len(refs) < 6 and 1 <= a <= b < a+9
                            and s["input_sha256"] != old["input_sha256"], "Invalid extra range")
                    extra = set(range(a,b+1))
                    require(extra.isdisjoint(all_original | added), "Repeated rows")
                    added.update(extra)
                    window.update(extra)
                else:
                    require(s == old, "Changed a slot without selecting a new range")
                windows.append(window)
            require(arm["in_one_request"] == sorted(uid for uid,ns in needed.items() if any(ns <= w for w in windows)),
                    "Coverage does not follow from source ranges")
            require(arm["newly_exposed_target_lines"] == {uid:sorted(hit) for uid,ns in row["missing_lines"].items()
                    if (hit := added.intersection(ns))}, "Target lines do not match added ranges")
            results[sample][mode] = {"authoring_slots":len(arm["slots"]), "changed_slots":sum(bool(s["extra"]) for s in arm["slots"]),
                "additional_rows":sum(s["extra"][1]-s["extra"][0]+1 for s in arm["slots"] if s["extra"]),
                "covered":len(arm["in_one_request"]), "gained":sorted(gain),
                "target_gained":sorted(gain & set(row["missing_in_requests"])),
                "target_rows_added":len({n for ns in arm["newly_exposed_target_lines"].values() for n in ns})}
    return results


def web_results():
    data = read(OUT)
    results = summarize(data)
    return {sample:{"arms":arms, "run":data[sample]["run"], "eid":data[sample]["evidence_id"],
                    "gaps":data[sample]["missing_lines"]} for sample,arms in results.items()}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--collect",action="store_true")
    cli.add_argument("--verify-private",action="store_true")
    args = cli.parse_args()
    if args.collect:
        result = collect()
        summarize(result)
        dump_json(OUT,result)
    data = read(OUT)
    if args.verify_private:
        require(collect() == data, "Private replay differs from public receipt")
    print(json.dumps(summarize(data),indent=2))
