"""Measure recorded prompts without treating historical answers as approved examples."""
import argparse
from collections import Counter
from hashlib import sha256
import json

from lab_web.cases import ROOT, directory, read
from stealer_agent.journal import dump_json
from training.export_reviews import list_sources
from training.review_cards import candidates, digest, require


CONFIG = ROOT / "training/configs/qwen3-review.json"
FIELD = ROOT / "deliverables/real-demo-evidence/web-field-review.json"
RECEIPT = ROOT / "training/qwen3-review-inventory.json"
TOKENIZER = ROOT / "private/qwen3-review-tokenizer"
FILES = {
    "tokenizer.json": "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4",
    "tokenizer_config.json": "d5d09f07b48c3086c508b30d1c9114bd1189145b74e982a265350c923acd8101",
    "config.json": "f7c4eadfbbf522470667b797a3c89be2524832d2d599797248dc304fff447c30",
}


def tokenizer(fetch):
    from transformers import AutoTokenizer

    config = read(CONFIG)
    if fetch:
        from huggingface_hub import hf_hub_download

        for filename in FILES:
            hf_hub_download(config["base_model_id"], filename, revision=config["base_revision"],
                            local_dir=TOKENIZER, token=False)
    for filename, checksum in FILES.items():
        require(sha256((TOKENIZER / filename).read_bytes()).hexdigest() == checksum, "Tokenizer differs")
    return AutoTokenizer.from_pretrained(TOKENIZER, local_files_only=True, trust_remote_code=False)


def collect(tok):
    from training.train_lora import encode_record
    config = read(CONFIG)
    sources = list_sources()
    from eval.web_v5_review import checked_review
    review = checked_review(private=True, field=True)
    field = {case["run"]: name for name, case in review["cases"].items()}
    counts = Counter()
    seen = set()
    with_prompts = set()
    tokens = []
    subset = {}
    inputs = []
    for sample, source in sources.items():
        for run in source["runs"]:
            cards = candidates(run)
            inputs.append([run, sha256((directory(run) / "events.jsonl").read_bytes()).hexdigest()])
            counts["runs"] += 1
            counts["with_cards"] += bool(cards)
            counts["requests"] += len(cards)
            sizes = []
            for row in cards.values():
                # Teacher-forced formatting check only, not an update or a label.
                encoded = encode_record({**row, "completion": row["observed"]}, tok, 100_000)
                size = len(encoded["input_ids"])
                prompt_size = encoded["labels"].count(-100)
                sizes.append([prompt_size, size])
                tokens.append(size)
                counts["over_old_limit"] += size > 512
                counts["over_3072"] += size > 3072
                counts["over_candidate_limit"] += size > config["max_seq_length"]
                if row["excluded"]:
                    counts["withheld"] += 1
                    continue
                with_prompts.add(sample)
                seen.add(row["prompt_sha256"])
                counts["visible"] += 1
            if run in field:
                require(sizes, "Missing historical reviews")
                grades = {r["id"]: r for r in review["cases"][field[run]]["claims"]}
                # On this cohort no later filter changed the card-review decisions.
                require(all(grades[cid]["kept"] == row["observed"]["supported"]
                            for cid, row in cards.items()), "Later filter changed the original decision")
                subset[field[run]] = {
                    "claim_ids": list(cards),
                    "requests": len(cards), "visible": sum(not row["excluded"] for row in cards.values()),
                    "prompt_min": min(r[0] for r in sizes), "prompt_max": max(r[0] for r in sizes),
                    "full_max": max(r[1] for r in sizes),
                }
    require(len(subset) == len(field) == 3, "Missing web cohort")
    return {"scope": "Local VM journal inventory and tokenizer dry run only. No annotations or updates.",
            "base_revision": config["base_revision"], "tokenizer_sha256": FILES, "input_digest": digest(sorted(inputs)),
            "limits": {"old": 512, "intermediate": 3072, "candidate": config["max_seq_length"]},
            "counts": {**counts, "samples": len(sources), "visible_samples": len(with_prompts),
                       "distinct_visible_prompts": len(seen), "min_tokens": min(tokens), "max_tokens": max(tokens)},
            "field": subset, "review_digest": digest(review), "training_performed": False}


def review_coverage(review, field):
    """Change only the recorded card decisions. Keep the drafts and other checks fixed."""
    current = set()
    hypothetical = set()
    draft = set()
    gaps = Counter()
    for name, case in review["cases"].items():
        # The clean control is graded by sentence, without a reference checklist.
        if "atomic" not in review["scores"][name]["final"]:
            continue
        ids = set(field[name]["claim_ids"])
        for claim in case["claims"]:
            # Two sentences can support one reference item. Scope identifiers to each file.
            units = {(name, unit) for unit in claim["units"]}
            draft.update(units)
            if claim["kept"]:
                current.update(units)
            keep = claim["label"] == "correct" if claim["id"] in ids else claim["kept"]
            if keep:
                hypothetical.update(units)
        gaps.update({reason: len(items) for reason, items in case["gaps"].items()})

    actual = review["scores"]["final"]["atomic"]
    total = actual["correct"] + actual["missed"]
    require(len(current) == actual["correct"] and gaps.total() == actual["missed"]
            and len(draft) == review["scores"]["raw"]["atomic"]["correct"],
            "Coverage differs from the reviewed cohort")
    return {
        "reference_items": total,
        "reported": len(current),
        "if_card_decisions_matched_grades": len(hypothetical),
        "all_draft_items": len(draft),
        "required_for_recall_70": (7 * total + 9) // 10,
        "gaps": dict(gaps),
    }


def published():
    """Recount the decisions against the published development review, including rejected correct claims."""
    data = read(RECEIPT)
    review = read(FIELD)
    config = read(CONFIG)
    counts = data["counts"]
    require(data["review_digest"] == digest(review) and data["base_revision"] == config["base_revision"]
            and data["tokenizer_sha256"] == FILES and data["training_performed"] is False
            and data["limits"]["candidate"] == config["max_seq_length"]
            and counts["withheld"] + counts["visible"] == counts["requests"]
            and counts["distinct_visible_prompts"] <= counts["visible"]
            and data["field"].keys() == review["cases"].keys(), "Different Qwen review inventory")
    result = {}
    for name, subset in data["field"].items():
        claims = {r["id"]: r for r in review["cases"][name]["claims"]}
        ids = subset["claim_ids"]
        require(len(ids) == len(set(ids)) == subset["requests"], "Missing or duplicate observation")
        result[name] = {"requests": len(ids), "visible": subset["visible"],
                        "accepted_incorrect": sum(claims[c]["kept"] and claims[c]["label"] == "incorrect" for c in ids),
                        "accepted_unsupported": sum(claims[c]["kept"] and claims[c]["label"] == "unsupported" for c in ids),
                        "rejected_correct": sum(not claims[c]["kept"] and claims[c]["label"] == "correct" for c in ids)}
    sentences = {stage: score_rows["claims"] for stage, score_rows in review["scores"].items()
                 if stage in ("raw", "final")}
    return {"counts": counts, "decisions": result, "limit": config["max_seq_length"],
            "sentence_counts": sentences,
            "review_coverage": review_coverage(review, data["field"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch-tokenizer", action="store_true")
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--verify-private", action="store_true")
    parser.add_argument("--published", action="store_true", help="Recount the published development subset only")
    args = parser.parse_args()
    if args.published:
        require(not (args.verify_private or args.record or args.fetch_tokenizer), "Select a single verification mode")
        print(json.dumps(published(), indent=2))
        raise SystemExit(0)
    result = collect(tokenizer(args.fetch_tokenizer))
    if args.record:
        require(not RECEIPT.exists(), "Existing inventory is frozen")
        dump_json(RECEIPT, result)
    if args.verify_private:
        require(read(RECEIPT) == result, "Inventory differs. Check for new runs before comparing.")
    print(json.dumps(result, indent=2))
