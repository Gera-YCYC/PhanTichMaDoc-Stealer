"""Fit per-capability log prevalence ratios on the earlier, hash-pinned EMBER .NET weeks."""

import argparse
from collections import Counter
from hashlib import sha256, file_digest
import json
import math
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from stealer_agent.capa_triage import capabilities, feature
from stealer_agent.journal import canonical, dump_json

PLAN = ROOT / "eval/corpora/ember-capa-plan.json"
BASE = ROOT / "training/experiments/ember-capa-v1"
CACHE = ROOT / "private/ember-features"


def rows(archive, info, weeks, prior):
    with archive.open("rb") as source:
        if archive.stat().st_size != info["bytes"] or file_digest(source, "sha256").hexdigest() != info["sha256"]:
            raise ValueError("Unexpected EMBER feature archive")
    seen = set()
    with ZipFile(archive) as z:
        members = sorted(z.namelist())
        split = "train" if info["file"] == "Dot_Net_train.zip" else "test"
        if len(members) != {"train": 52, "test": 12}[split] or any(
            not m.endswith(f"_Dot_Net_{split}.jsonl") for m in members
        ):
            raise ValueError("Unexpected .NET feature members")
        for i, member in enumerate(members):
            week = i if split == "train" else 52 + i
            if week not in weeks:
                continue
            with z.open(member) as stream:
                for line, raw in enumerate(stream, 1):
                    row = json.loads(raw)
                    digest = row["sha256"]
                    if row["week_id"] != week or row["file_type"] != "Dot_Net":
                        raise ValueError("Unexpected EMBER type or week")
                    if digest in seen or digest in prior:
                        continue
                    seen.add(digest)
                    if row["label"] == 0:
                        label = "benign"
                    elif row["label"] == 1 and {"stealer", "passwordstealer"}.intersection(row.get("behavior") or []):
                        label = "malicious"
                    else:
                        continue
                    yield week, member, line, raw, row, label


def fit_and_select(plan):
    counts, tags, train_hashes = Counter(), {"malicious": Counter(), "benign": Counter()}, set()
    prior = set(plan["prior_project_file_hashes"])
    info = plan["archives"]["train"]
    for _, _, _, _, row, label in rows(CACHE / info["file"], info, plan["train_weeks"], prior):
        train_hashes.add(row["sha256"])
        counts[label] += 1
        tags[label].update(feature(r) for r in capabilities(row.get("caps"), plan["namespaces"]))
    terms = learn_terms(counts, tags, plan["minimum_training_files_for_feature"])
    model = {"method": "capa-file-prevalence/1", "plan_sha256": sha256(PLAN.read_bytes()).hexdigest(),
             "counts": dict(counts), "training_sha256_set_digest": sha256(canonical(sorted(train_hashes))).hexdigest(),
             "terms": terms}
    info = plan["archives"]["test"]
    selected, eligible = {}, Counter()
    for week, member, line, raw, row, label in rows(CACHE / info["file"], info, plan["test_weeks"], prior | train_hashes):
        eligible[label] += 1
        key = (week, label)
        if key in selected and selected[key]["sha256"] <= row["sha256"]:
            continue
        selected[key] = {"week": week, "sha256": row["sha256"], "member": member, "physical_line": line,
                         "line_sha256": sha256(raw).hexdigest(), "label": label, "source_label": row["label"],
                         "behavior": row["behavior"], "records": capabilities(row.get("caps"), plan["namespaces"])}
    if len(selected) != len(plan["test_weeks"]) * 2:
        raise ValueError("One or more test strata are empty")
    cohort = {"model_sha256": sha256(canonical(model)).hexdigest(), "eligible_counts": dict(eligible),
              "samples": sorted(selected.values(), key=lambda r: r["sha256"])}
    return model, cohort


def learn_terms(counts, tags, minimum):
    if min(counts.get(k, 0) for k in tags) == 0:
        raise ValueError("Both training classes are required")
    terms = {}
    for name in sorted(tags["benign"].keys() | tags["malicious"].keys()):
        benign, stealer = tags["benign"][name], tags["malicious"][name]
        if benign + stealer >= minimum:
            weight = math.log2(((stealer + 1) / (counts["malicious"] + 2)) /
                               ((benign + 1) / (counts["benign"] + 2)))
            terms[name] = {"benign": benign, "malicious": stealer, "weight": round(weight, 8)}
    return terms


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--verify", action="store_true")
    args = cli.parse_args()
    plan = json.loads(PLAN.read_bytes())
    model, cohort = fit_and_select(plan)
    for name, data in (("model", model), ("cohort", cohort)):
        path = BASE / (name + ".json")
        if args.verify or path.exists():
            if data != json.loads(path.read_bytes()):
                raise ValueError(f"Different {name} on recomputation")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            dump_json(path, data)
    print("fit:", model["counts"], "weights:", len(model["terms"]), "test eligible:", cohort["eligible_counts"],
          "selected:", len(cohort["samples"]))
