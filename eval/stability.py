"""Exact intersection/union agreement for three runs on the same sample/model."""
import argparse
import json
from hashlib import sha256
from pathlib import Path


def claim_key(claim):
    kind = claim["kind"]
    if kind == "ioc":
        return kind, claim["value"]
    if kind == "attack":
        return kind, claim["technique_id"]
    return kind, claim["text"].strip()


def calculate(reports):
    if len(reports) != 3:
        raise ValueError("Exactly three reports are required")
    ids = [r.get("run_id") for r in reports]
    if not all(isinstance(i, str) and i for i in ids) or len(set(ids)) != 3:
        raise ValueError("Each report must identify a different run")
    identities = {(r.get("sample_sha256"), r["model"].get("digest")) for r in reports}
    if len(identities) != 1 or not all(next(iter(identities))):
        raise ValueError("Three runs must share a verified sample hash and model digest")
    sets = []
    for report in reports:
        if not report["status"].startswith("completed"):
            raise ValueError("Incomplete runs cannot be used to claim stability")
        sets.append({claim_key(c) for c in report["analysis"]["claims"]})
    common, union = set.intersection(*sets), set.union(*sets)
    return {"stable_claims": len(common), "union_claims": len(union),
            "stability": len(common) / len(union) if union else None,
            "verdict_agreement": len({r["analysis"]["verdict"] for r in reports}) == 1,
            "method": "exact canonical values; wording differences count as unstable; empty set is undefined"}


def from_journals(paths):
    from stealer_agent.journal import canonical, verified_entries

    fingerprints, reports = set(), []
    for path in map(Path, paths):
        report = json.loads(path.read_bytes())
        with path.with_name("events.jsonl").open("rb") as stream:
            events = iter(verified_entries(stream))
            first = next(events, {})
            if first.get("event") != "run_started":
                raise ValueError("Missing run configuration")
            manifests = []
            last = first
            for last in events:
                if last["event"] == "source_version":
                    digest = sha256(canonical(last["files"])).hexdigest()
                    if not last["files"] or digest != last["manifest_sha256"]:
                        raise ValueError("Invalid source manifest")
                    manifests.append(digest)
        if last.get("event") != "run_finished" or last["result"] != report or len(manifests) != 1:
            raise ValueError("Cannot verify this report and source against its journal")
        fingerprints.add((manifests[0], sha256(canonical(first["config"])).hexdigest()))
        reports.append(report)
    if len(fingerprints) != 1:
        raise ValueError("Agent source or settings changed across the runs")
    return calculate(reports)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("reports", nargs=3)
    args = parser.parse_args()
    print(json.dumps(from_journals(args.reports), indent=2))
