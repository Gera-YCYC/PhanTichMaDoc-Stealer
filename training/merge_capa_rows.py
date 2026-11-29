"""Reconcile all capa rows of a weekly EMBER hash before training or inference."""
import argparse
from collections import Counter
import json
from hashlib import file_digest, sha256
from zipfile import ZipFile

from training.train_capa_ranker import ROOT, BASE, CACHE, PLAN, learn_terms
from stealer_agent.capa_triage import capabilities, feature
from stealer_agent.journal import canonical, dump_json

MERGED = ROOT / "training/experiments/ember-capa-merged"
PROTOCOL = ROOT / "eval/corpora/ember-capa-merged-plan.json"


def merged_plan():
    extra = json.loads(PROTOCOL.read_bytes())
    first = json.loads((BASE / "cohort.json").read_bytes())
    if (extra["first_plan_sha256"] != sha256(PLAN.read_bytes()).hexdigest() or
            extra["first_cohort_sha256"] != sha256(canonical(first)).hexdigest()):
        raise ValueError("Original protocol or roster changed")
    return {**json.loads(PLAN.read_bytes()), **extra}


def files(plan, split, excluded, selected_hashes=None):
    archive = CACHE / plan["archives"][split]["file"]
    seen = set(excluded)
    with archive.open("rb") as f:
        if file_digest(f, "sha256").hexdigest() != plan["archives"][split]["sha256"]:
            raise ValueError("Incorrect archive content")
    with ZipFile(archive) as z:
        for week, member in enumerate(sorted(z.namelist()), 0 if split == "train" else 52):
            if week not in plan[split + "_weeks"]:
                continue
            groups = {}
            with z.open(member) as stream:
                for line, raw in enumerate(stream, 1):
                    obj = json.loads(raw)
                    h = obj["sha256"]
                    if obj["week_id"] != week or obj["file_type"] != "Dot_Net":
                        raise ValueError("Unexpected record type or week")
                    if h in seen or (selected_hashes is not None and h not in selected_hashes):
                        continue
                    group = groups.setdefault(h, {"source_label": obj["label"], "behavior": set(),
                                                  "rows": [], "by_feature": {}})
                    if obj["label"] != group["source_label"]:
                        raise ValueError("Conflicting file labels within a SHA")
                    group["behavior"].update(obj.get("behavior") or [])
                    group["rows"].append({"line": line, "sha256": sha256(raw).hexdigest()})
                    for cap in capabilities(obj.get("caps"), plan["namespaces"]):
                        group["by_feature"].setdefault(feature(cap), (cap, line))
            seen.update(groups)
            for h, g in groups.items():
                if g["source_label"] == 0:
                    label = "benign"
                elif g["source_label"] == 1 and {"stealer", "passwordstealer"} & g["behavior"]:
                    label = "malicious"
                else:
                    continue
                cards, locations = [], {}
                for cid, (cap, line) in enumerate(g["by_feature"].values(), 1):
                    cards.append({**cap, "id": cid})
                    locations[str(cid)] = {"line": line, "cap_index": cap["id"]}
                yield {"week": week, "member": member, "sha256": h, "label": label,
                       "source_label": g["source_label"], "behavior": sorted(g["behavior"]),
                       "source_rows": g["rows"], "physical_line": g["rows"][0]["line"],
                       "locations": locations, "records": cards}


def audit_first_rows():
    cohort = json.loads((BASE / "cohort.json").read_bytes())
    samples = {s["sha256"]: s for s in cohort["samples"]}
    rows = []
    for merged in files(merged_plan(), "test", set(), samples):
        old = samples[merged["sha256"]]
        first = {"line": old["physical_line"], "sha256": old["line_sha256"]}
        if first != merged["source_rows"][0] or old["label"] != merged["label"] or old["member"] != merged["member"]:
            raise ValueError("Audit does not refer to the original physical row")
        rows.append({"sha256": old["sha256"], "label": old["label"], "member": old["member"],
                     "source_rows": merged["source_rows"], "eligible_in_first": len(old["records"]),
                     "eligible_after_merge": len(merged["records"])})
    if len(rows) != len(samples):
        raise ValueError("Incomplete first-cohort audit")
    return rows


def fit():
    plan = merged_plan()
    first = json.loads((BASE / "cohort.json").read_bytes())
    excluded = set(plan["prior_project_file_hashes"]) | {s["sha256"] for s in first["samples"]}
    tags = {k: Counter() for k in ("malicious", "benign")}
    counts, nonempty, hashes = Counter(), Counter(), set()
    for row in files(plan, "train", excluded):
        k = row["label"]
        counts[k] += 1
        nonempty[k] += bool(row["records"])
        hashes.add(row["sha256"])
        tags[k].update(feature(r) for r in row["records"])
    model = {"method": "merged-capa-file-prevalence/1", "plan_sha256": sha256(PROTOCOL.read_bytes()).hexdigest(),
             "counts": counts, "files_with_features": nonempty, "terms": learn_terms(counts, tags, plan["minimum_training_files_for_feature"]),
             "training_sha256_set_digest": sha256(canonical(sorted(hashes))).hexdigest()}
    selected, eligible = {}, Counter()
    for row in files(plan, "test", excluded | hashes):
        key = row["week"], row["label"]
        eligible[row["label"]] += 1
        if key not in selected or row["sha256"] < selected[key]["sha256"]:
            selected[key] = row
    cohort = {"model_sha256": sha256(canonical(model)).hexdigest(), "eligible_counts": eligible,
              "samples": sorted(selected.values(), key=lambda r: r["sha256"])}
    if len(selected) != len(plan["test_weeks"]) * 2:
        raise ValueError("Missing weekly stratum")
    return model, cohort


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--verify", action="store_true")
    cli.add_argument("--audit-first", action="store_true", help="check the original cohort against every physical row")
    args = cli.parse_args()
    if args.audit_first:
        target = MERGED / "first-cohort-source-audit.json"
        rows = audit_first_rows()
        if args.verify or target.exists():
            if json.loads(target.read_bytes()) != rows:
                raise ValueError("Original source audit differs")
        else:
            dump_json(target, rows)
        print("Original files with additional eligible capabilities after merging:",
              sum(r["eligible_after_merge"] > r["eligible_in_first"] for r in rows), "/", len(rows))
        raise SystemExit(0)
    model, cohort = fit()
    for name, data in (("model", model), ("cohort", cohort)):
        path = MERGED / (name + ".json")
        if args.verify or path.exists():
            if json.loads(path.read_bytes()) != data:
                raise ValueError("Recomputed output differs: " + name)
        else:
            dump_json(path, data)
    print("Train files:", model["counts"], "with features:", model["files_with_features"],
          "weights:", len(model["terms"]), "held out:", len(cohort["samples"]))
