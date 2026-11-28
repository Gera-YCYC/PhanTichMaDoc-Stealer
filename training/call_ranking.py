"""Reproduce the call-location experiment on four hash-pinned clean source files.

Default verification retrains from the public numeric rows. Fetching source is
optional and explicit; it is read as UTF-8 by a syntax parser, never imported.
"""
import argparse
from collections import defaultdict
from hashlib import sha256
import io
import json
import math
from pathlib import Path
from urllib.request import urlopen
import zipfile

from stealer_agent.journal import canonical, dump_json
from training.train_ranker import probability, train
from vm_tools.code_search import FEATURES, VERSION, candidates

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "training/corpus/call-ranking-plan.json"
ORIGINAL = ROOT / "training/corpus/code-reference-v1.json"
DEPLOYED = ROOT / "vm_tools/code_ranker.json"
DATA = ROOT / "training/corpus/call-ranking-rows.json"
RESULT = ROOT / "training/experiments/call-ranking/receipt.json"
CACHE = ROOT / "private/ranker-source-study"


def read(path):
    return json.loads(path.read_bytes())


def digest(b):
    return sha256(b).hexdigest()


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def source_bytes(item, fetch):
    cache = CACHE / item["id"]
    if fetch and not cache.is_file():
        with urlopen(item["url"], timeout=30) as response:
            data = response.read(4_000_001)
        if "member" in item:
            ensure(digest(data) == item["wheel_sha256"], "Wheel digest mismatch")
            data = zipfile.ZipFile(io.BytesIO(data)).read(item["member"])
        ensure(digest(data) == item["sha256"], "Source digest mismatch")
        CACHE.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(data)
    raw = cache.read_bytes()
    ensure(len(raw) == item["bytes"] and digest(raw) == item["sha256"], "Local source mismatch")
    return raw


def callee(node, language):
    target = node.child_by_field_name("function")
    if target is None:
        return None
    if language == "python" and target.type == "attribute":
        target = target.child_by_field_name("attribute")
    elif language == "csharp":
        if target.type == "conditional_access_expression":
            target = target.named_children[-1]
        if target.type in {"member_access_expression", "member_binding_expression"}:
            target = target.child_by_field_name("name")
        if target is not None and target.type == "generic_name":
            target = target.named_children[0]
    return target if target is not None and target.type == "identifier" else None


def extract(raw, language):
    """The gold line is the callee's identifier, even across a line break."""
    from tree_sitter import Language, Parser
    import tree_sitter_c_sharp
    import tree_sitter_python
    from vm_tools.syntax_context import walk
    grammar = tree_sitter_python if language == "python" else tree_sitter_c_sharp
    tree = Parser(Language(grammar.language())).parse(raw)
    ensure(not tree.root_node.has_error, "Parse error in study file")
    decl = {"function_definition"} if language == "python" else {"method_declaration", "local_function_statement"}
    call_type = "call" if language == "python" else "invocation_expression"
    names, call_lines = set(), defaultdict(set)
    for node in walk(tree.root_node):
        if node.type in decl:
            name = node.child_by_field_name("name").text.decode("utf8")
            if name.isascii() and name.isidentifier() and len(name) >= 3:
                names.add(name)
        elif node.type == call_type:
            ident = callee(node, language)
            if ident is not None:
                call_lines[ident.text.decode("utf8")].add(ident.start_point.row + 1)
    # Match parser coordinates (LF delimits a physical source line).
    lines = [{"line":i, "text":s.removesuffix("\r")} for i,s in enumerate(raw.decode("utf8").split("\n"), 1)]
    groups = []
    for name in sorted(names):
        hits = candidates({"lines":lines}, name)
        if len(hits) < 2:
            continue
        rows = []
        for hit in hits:
            line = hit["line"]
            rows.append([line, int(line in call_lines[name]), hit["features"], digest(lines[line-1]["text"].encode())])
        ensure(sum(r[1] for r in rows) == len(call_lines[name]), "Missing callee in candidates")
        groups.append({"query":name, "rows":rows})
    return groups


def collect(fetch=False):
    plan = read(PLAN)
    return {"plan_sha256":digest(PLAN.read_bytes()), "feature_version":VERSION, "features":list(FEATURES),
            "row_columns":["line","callee_label","features","line_sha256"],
            "groups":{s["id"]:extract(source_bytes(s,fetch),s["language"]) for s in plan["sources"]}}


def flatten(groups):
    for group in groups:
        for line, label, values, anchor in group["rows"]:
            yield {"line":line, "label":label, "features":values, "query":group["query"], "anchor_sha256":anchor}


def evaluate(groups, models):
    result = []
    for group in groups:
        rows = list(flatten([group]))
        positives = [r["line"] for r in rows if r["label"]]
        positions = {}
        for key, model in models.items():
            ordered = sorted(rows, key=lambda r:(-round(probability(r,*model),6), r["line"])) if model else rows
            positions[key] = {"first":ordered[0]["line"],
                              "first_correct_rank":next((i for i,r in enumerate(ordered,1) if r["label"]), None)}
        result.append({"query":group["query"], "candidates":len(rows), "called_at":positives, "rankings":positions})
    return result


def summarize(trials):
    answerable = sum(bool(r["called_at"]) for r in trials)
    scores = {}
    for name in ("source_order","deployed","candidate"):
        ranks = [r["rankings"][name]["first_correct_rank"] for r in trials]
        hits = ranks.count(1)
        scores[name] = {"hits":hits, "top1_all":hits/len(ranks) if ranks else None,
                        "top1_answerable":hits/answerable if answerable else None,
                        "mrr_all":sum(1/n for n in ranks if n)/len(ranks) if ranks else None}
    changes = [(r["rankings"]["deployed"]["first_correct_rank"] == 1,
                r["rankings"]["candidate"]["first_correct_rank"] == 1) for r in trials]
    return {"queries":len(trials), "answerable":answerable, "unanswerable":len(trials)-answerable,
            "scores":scores, "rescued":changes.count((False, True)), "regressed":changes.count((True, False))}


def experiment(data):
    plan, original, frozen = read(PLAN), read(ORIGINAL), read(DEPLOYED)
    ensure(data["plan_sha256"] == digest(PLAN.read_bytes()) and
           data["features"] == original["features"] == frozen["features"] == list(FEATURES)
           and data["feature_version"] == original["feature_version"] == frozen["feature_version"] == VERSION,
           "Plan or feature contract changed")
    specs = {s["id"]:s for s in plan["sources"]}
    ensure(len(specs) == len(plan["sources"]) and set(specs) == set(data["groups"]), "Source set mismatch")
    new_shas = {s["sha256"] for s in specs.values()}
    ensure(len(new_shas) == len(specs) and not new_shas & {r["sample_sha256"] for r in original["rows"]},
           "Source file reused")
    base_train = [r for r in original["rows"] if r["split"] == "train"]
    extra_train, test_rows = [], []
    for key, spec in specs.items():
        rows = list(flatten(data["groups"][key]))
        target = extra_train if spec["split"] == "train" else test_rows
        target.extend({**r, "split":spec["split"]} for r in rows)
    cfg = plan["fit"]
    w, bias, losses = train({"rows":base_train+extra_train, "features":data["features"]},
                            cfg["epochs"], cfg["learning_rate"], cfg["l2"])
    models = {"source_order":None, "deployed":(frozen["weights"],frozen["bias"]), "candidate":(w,bias)}
    trials = {k:evaluate(data["groups"][k], models) for k in specs}
    held = [r for k,s in specs.items() if s["split"] == "test" for r in trials[k]]
    legacy_tests = defaultdict(list)
    for r in original["rows"]:
        if r["split"] != "train":
            legacy_tests[r["split"],r["sample"],r["query"]].append(
                [r["line"],r["label"],r["features"],r["anchor_sha256"]])
    legacy = defaultdict(list)
    for (split,sample,query), rows in sorted(legacy_tests.items()):
        legacy[split].extend(evaluate([{"query":query,"rows":sorted(rows)}], models))
    line_keys = lambda rows:{(r["query"],r["anchor_sha256"]) for r in rows}
    return {"plan_sha256":digest(PLAN.read_bytes()), "original_corpus_sha256":digest(ORIGINAL.read_bytes()),
            "source_rows_sha256":digest(canonical(data)), "deployed_sha256":digest(DEPLOYED.read_bytes()),
            "fit":cfg, "original_training_rows":len(base_train), "additional_training_rows":len(extra_train),
            "test_rows":len(test_rows), "shared_query_and_line_hashes":len(line_keys(base_train+extra_train) & line_keys(test_rows)),
            "candidate":{"weights":w,"bias":bias}, "train_loss":[r["train_binary_cross_entropy_plus_l2"] for r in losses],
            "by_source":{k:summarize(items) for k,items in trials.items()}, "clean_test":summarize(held),
            "original_held_out":{k:summarize(v) for k,v in legacy.items()}, "trials":trials}


def equivalent(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equivalent(a[k],b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(equivalent(x,y) for x,y in zip(a,b))
    if isinstance(a, float):
        return math.isclose(a,b,abs_tol=1e-12,rel_tol=0)
    return a == b


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch",action="store_true",help="Download missing pinned source into a private cache")
    parser.add_argument("--check-source",action="store_true",help="Re-extract numeric rows from cached source")
    parser.add_argument("--record",action="store_true",help="Write the source-derived corpus and training receipt")
    args = parser.parse_args()
    if args.record:
        data = collect(args.fetch)
        dump_json(DATA,data)
        dump_json(RESULT,experiment(data))
    elif args.fetch or args.check_source:
        ensure(collect(args.fetch) == read(DATA), "Numeric rows differ from source")
    result = experiment(read(DATA))
    ensure(equivalent(result,read(RESULT)), "Training or ranking differs from the recorded run")
    print(json.dumps({k:result[k] for k in ("original_training_rows","additional_training_rows","test_rows",
                                         "shared_query_and_line_hashes","clean_test","original_held_out")}))
