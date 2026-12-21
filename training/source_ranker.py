"""Train a code-reference ranker on hash-pinned C# and Python source archives."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
from importlib.metadata import version
import json
import math
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import time
from urllib.request import urlopen

from stealer_agent.journal import canonical, dump_json
from training.call_ranking import callee, digest, ensure, evaluate, read, summarize
from training.train_ranker import train
from vm_tools.code_search import FEATURES, VERSION, candidates, load_model
from vm_tools.syntax_context import walk


ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "training/corpus/source-ranker-10k.json"
CACHE = ROOT / "private/source-ranker-10k"
OUT = ROOT / "training/experiments/source-ranker-10k"
DATA = OUT / "rows.jsonl.gz"


def sha_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def archive(spec, fetch):
    path = CACHE / (spec["name"] + ".tar.gz")
    if not path.exists() and fetch:
        url = spec["url"]
        ensure(url.startswith(("https://codeload.github.com/dotnet/", "https://files.pythonhosted.org/")),
               "Unexpected archive provider")
        CACHE.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=CACHE) as temp:
            part = Path(temp) / "source"
            with urlopen(url, timeout=90) as response, part.open("wb") as out:
                while block := response.read(256 * 1024):
                    out.write(block)
                    ensure(out.tell() <= spec["bytes"], "Download exceeds locked size")
            ensure(sha_file(part) == spec["sha256"], "Downloaded archive digest differs")
            part.replace(path)
    ensure(path.stat().st_size == spec["bytes"] and sha_file(path) == spec["sha256"],
           "Local archive differs: " + spec["name"])
    return path


def parser_for(language):
    from tree_sitter import Language, Parser
    import tree_sitter_c_sharp
    import tree_sitter_python
    grammar = tree_sitter_python if language == "python" else tree_sitter_c_sharp
    return Parser(Language(grammar.language()))


def query_group(raw, parser, language):
    """Choose one ambiguous query, keeping all candidate rows and exact callee labels."""
    source = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    lines = [{"line": n, "text": line} for n, line in enumerate(source.split("\n"), 1)]
    if max(len(line["text"]) for line in lines) > 1500:
        return None
    tree = parser.parse(source.encode())
    if tree.root_node.has_error:
        return None
    call_type = "call" if language == "python" else "invocation_expression"
    calls = defaultdict(set)
    declarations = set()
    for node in walk(tree.root_node):
        if node.type in {"method_declaration", "function_definition", "local_function_statement"}:
            name = node.child_by_field_name("name")
            if name is not None:
                declarations.add(name.text.decode())
        if node.type != call_type:
            continue
        ident = callee(node, language)
        if ident is not None:
            name = ident.text.decode()
            if name.isascii() and name.isidentifier() and 3 <= len(name) <= 80:
                calls[name].add(ident.start_point.row + 1)

    # Prefer a declaration and its uses in one file. Hash order breaks ties independently of scores.
    folded = source.casefold()
    order = sorted(calls, key=lambda name: (name not in declarations, digest(name.encode())))
    for name in order:
        if len(calls[name]) >= 16 or folded.count(name.casefold()) <= len(calls[name]):
            continue
        hits = candidates({"lines": lines}, name)
        if not len(calls[name]) < len(hits) <= 16:
            continue
        rows = [[hit["line"], int(hit["line"] in calls[name]), hit["features"],
                 digest(lines[hit["line"] - 1]["text"].encode())] for hit in hits]
        ensure(sum(r[1] for r in rows) == len(calls[name]), "Lost a callee")
        return {"query": name, "rows": rows}
    return None


def source_groups(spec, path):
    language = spec["language"]
    ext = ".py" if language == "python" else ".cs"
    parser = parser_for(language)
    with tarfile.open(path, "r:gz") as package:
        for member in package:
            if not member.isfile() or not 250 <= member.size <= 100000 or not member.name.endswith(ext):
                continue
            if member.name.lower().endswith((".g.cs", ".designer.cs", ".generated.cs", "_pb2.py")):
                continue
            with package.extractfile(member) as stream:
                raw = stream.read()
            try:
                group = query_group(raw, parser, language)
            except UnicodeDecodeError:
                continue
            if group:
                yield {"project": spec["name"], "split": spec["split"], "language": language,
                       "member": member.name, "file_sha256": digest(raw),
                       "normalized_sha256": digest(b" ".join(raw.split())), **group}


def anchors(group):
    return {(group["query"], row[3]) for row in group["rows"]}


def build_data(plan, fetch):
    OUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUT) as temp:
        staged = Path(temp) / DATA.name
        seen_files = set()
        previous_anchors = set()
        with staged.open("wb") as stream, gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as out:
            for split in ("test", "validation", "train"):
                current = set()
                for spec in plan["sources"]:
                    if spec["split"] != split:
                        continue
                    count = 0
                    for group in source_groups(spec, archive(spec, fetch)):
                        key = group["normalized_sha256"]
                        if key in seen_files or previous_anchors.intersection(anchors(group)):
                            continue
                        seen_files.add(key)
                        current.update(anchors(group))
                        out.write(canonical(group) + b"\n")
                        count += 1
                        if count == spec["quota"]:
                            break
                    print(spec["name"], count, "files", flush=True)
                    ensure(count == spec["quota"], "Insufficient eligible files in " + spec["name"])
                previous_anchors.update(current)
        expected = plan.get("rows_sha256")
        ensure(not expected or sha_file(staged) == expected, "Extracted corpus differs")
        staged.replace(DATA)


def checked_groups(plan, path):
    projects = {item["name"]: item for item in plan["sources"]}
    ensure(len(projects) == len(plan["sources"]), "Repeated project")
    counts = Counter()
    files = set()
    seen_anchors = {}
    groups = []
    with gzip.open(path, "rb") as source:
        for line in source:
            item = json.loads(line)
            spec = projects[item["project"]]
            ensure((item["language"], item["split"]) == (spec["language"], spec["split"]), "Wrong split")
            key = item["normalized_sha256"]
            ensure(key not in files, "Duplicate source file")
            files.add(key)
            for anchor in anchors(item):
                ensure(seen_anchors.setdefault(anchor, item["split"]) == item["split"], "Repeated anchor across splits")
            ensure({r[1] for r in item["rows"]} == {0, 1}, "Missing positive or negative example")
            ensure(all(len(r[2]) == len(FEATURES) and all(map(math.isfinite, r[2]))
                       for r in item["rows"]), "Bad feature vector")
            counts[item["project"]] += 1
            groups.append(item)
    ensure(counts == {k: v["quota"] for k, v in projects.items()}, "Mismatched source counts")
    ensure(sum(g["split"] == "train" for g in groups) == 10000, "Expected 10000 training files")
    return groups


def profile(groups):
    return {
        "files": len(groups),
        "languages": dict(Counter(g["language"] for g in groups)),
        "projects": dict(Counter(g["project"] for g in groups)),
        "rows": sum(len(g["rows"]) for g in groups),
        "positive_rows": sum(r[1] for g in groups for r in g["rows"]),
    }


def experiment(groups, plan):
    parts = {split: [g for g in groups if g["split"] == split] for split in ("train", "validation", "test")}
    rows = [{"features": features, "label": label, "split": "train"}
            for group in parts["train"] for _, label, features, _ in group["rows"]]
    fit = plan["fit"]
    started = time.perf_counter()
    weights, bias, history = train({"rows": rows, "features": list(FEATURES)},
                                   fit["epochs"], fit["learning_rate"], fit["l2"])
    seconds = round(time.perf_counter() - started, 3)
    baseline = load_model()
    models = {"source_order": None, "deployed": (baseline["weights"], baseline["bias"]),
              "candidate": (weights, bias)}
    metrics = {}
    for split in ("validation", "test"):
        held = parts[split]
        metrics[split] = {"all": summarize(evaluate(held, models))}
        for lang in ("csharp", "python"):
            subset = [g for g in held if g["language"] == lang]
            metrics[split][lang] = summarize(evaluate(subset, models))
    model = {"kind": "logistic-code-reference-ranker", "feature_version": VERSION,
             "features": list(FEATURES), "weights": weights, "bias": bias,
             "dataset_sha256": sha_file(DATA), "run_id": "source-ranker-10k",
             "not_a_malware_classifier": True, "slm_weights_updated": False}
    receipt = {"scope": "One ambiguous call-location query per unique source file",
               "plan_sha256": sha_file(PLAN), "rows_sha256": sha_file(DATA),
               "deployed_sha256": baseline["sha256"], "candidate_deployed": False,
               "qwen_weights_updated": False, "fit": fit, "training_seconds": seconds,
               "splits": {s: profile(part) for s, part in parts.items()},
               "overlap": {"normalized_source_files": 0, "query_line_hash_pairs_across_splits": 0},
               "metrics": metrics, "train_loss_start": history[0]["train_binary_cross_entropy_plus_l2"],
               "train_loss_end": history[-1]["train_binary_cross_entropy_plus_l2"],
               "source_sha256": {path: sha_file(ROOT / path) for path in
                                  ("training/source_ranker.py", "training/train_ranker.py",
                                   "training/call_ranking.py", "vm_tools/code_search.py",
                                   "vm_tools/syntax_context.py")}}
    return model, history, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true", help="Parse locked archives and recreate numerical rows")
    parser.add_argument("--fetch", action="store_true", help="Download missing archives when rebuilding")
    parser.add_argument("--record", action="store_true", help="Record the first fit in an empty experiment directory")
    args = parser.parse_args()
    plan = read(PLAN)
    ensure(plan["feature_version"] == VERSION and plan["features"] == list(FEATURES), "Feature mismatch")
    ensure(not args.fetch or args.rebuild, "Use --fetch with --rebuild")
    if args.rebuild:
        for package, expected in plan["parser_versions"].items():
            ensure(version(package) == expected, "Parser version differs: " + package)
        build_data(plan, args.fetch)
    ensure(sha_file(DATA) == plan["rows_sha256"], "Corpus checksum mismatch")
    groups = checked_groups(plan, DATA)
    paths = [OUT / f for f in ("model.json", "loss.json", "receipt.json")]
    if args.record:
        ensure(not any(p.exists() for p in paths), "Existing training artifacts. Omit --record to verify.")
    print("Training on 10000 distinct files and evaluating held-out projects", flush=True)
    model, history, receipt = experiment(groups, plan)
    if args.record:
        with TemporaryDirectory(dir=OUT) as temp:
            for path, value in zip(paths, (model, history, receipt)):
                if path == paths[2]:
                    receipt["model_sha256"] = sha_file(Path(temp) / "model.json")
                    receipt["loss_sha256"] = sha_file(Path(temp) / "loss.json")
                dump_json(Path(temp) / path.name, value)
            for path in paths:
                (Path(temp) / path.name).replace(path)
    else:
        old_model, old_history, old = map(read, paths)
        ensure(sha_file(paths[0]) == old["model_sha256"] and sha_file(paths[1]) == old["loss_sha256"],
               "Stored training artifacts differ")
        for key in ("plan_sha256", "rows_sha256", "deployed_sha256", "fit", "splits", "metrics", "source_sha256"):
            ensure(receipt[key] == old[key], "Reproduction mismatch: " + key)
        params = [model["bias"], *model["weights"]]
        reference = [old_model["bias"], *old_model["weights"]]
        ensure(max(abs(a - b) for a, b in zip(params, reference, strict=True)) <= 1e-12, "Weights differ")
        loss_key = "train_binary_cross_entropy_plus_l2"
        ensure(max(abs(a[loss_key] - b[loss_key]) for a, b in zip(history, old_history, strict=True)) <= 1e-12,
               "Training losses differ")
        print("Reproduced weights, losses, split counts and ranking metrics")
    print(json.dumps({"splits": receipt["splits"], "test": receipt["metrics"]["test"]["all"],
                      "loss": [receipt["train_loss_start"], receipt["train_loss_end"]],
                      "seconds": receipt["training_seconds"]}, indent=2))


if __name__ == "__main__":
    main()
