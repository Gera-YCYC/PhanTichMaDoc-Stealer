"""Measure the two excerpts returned by the VM search implementation on the held-out sources."""
import argparse
from itertools import groupby
from operator import itemgetter

from training.call_ranking import PLAN, RESULT, ROOT, DEPLOYED, digest, ensure, read, source_bytes
from stealer_agent.journal import dump_json
from vm_tools.code_search import select_contexts

OUT = ROOT / "training/experiments/call-ranking/windows.json"


def intervals(numbers):
    spans = []
    for _, grouped in groupby(enumerate(numbers), lambda pair:pair[1]-pair[0]):
        group = list(map(itemgetter(1),grouped))
        spans.append([group[0], group[-1]])
    return spans


def measure():
    data = read(RESULT)
    models = {"source_order":None, "deployed":read(DEPLOYED), "candidate":data["candidate"]}
    sets = {}
    for s in read(PLAN)["sources"]:
        if s["split"] != "test":
            continue
        text = source_bytes(s,False).decode("utf8").split("\n")
        lines = [{"line":i, "text":v.removesuffix("\r")} for i,v in enumerate(text,1)]
        ensure(max(len(l["text"]) for l in lines) <= 600, "VM line splitting required")
        runs = []
        for t in data["trials"][s["id"]]:
            result = {}
            for key, model in models.items():
                observed, groups, total = select_contexts({"lines":lines}, t["query"],model,max_contexts=2)
                anchors = [g["anchor_line"] for g in groups]
                ensure(total == t["candidates"] and anchors[0] == t["rankings"][key]["first"], "Different candidate set")
                result[key] = {"anchors":anchors, "lines":intervals([row["line"] for row in observed])}
            runs.append({"query":t["query"], "modes":result})
        sets[s["id"]] = runs
    return {"ranker_receipt_sha256":digest(RESULT.read_bytes()),
            "retriever_sha256":digest((ROOT/"vm_tools/code_search.py").read_bytes()), "sets":sets}


def summarize(data):
    ranker = read(RESULT)
    ensure(data["ranker_receipt_sha256"] == digest(RESULT.read_bytes()), "Ranking receipt changed")
    ensure(data["retriever_sha256"] == digest((ROOT/"vm_tools/code_search.py").read_bytes()), "Retriever changed")
    ensure(set(data["sets"]) == {s["id"] for s in read(PLAN)["sources"] if s["split"]=="test"}, "Missing source")
    totals = {key:{"anchor_hits":0,"visible_hits":0,"queries":0} for key in ("source_order","deployed","candidate")}
    for key, runs in data["sets"].items():
        for row, expected in zip(runs, ranker["trials"][key], strict=True):
            ensure(row["query"] == expected["query"] and set(row["modes"]) == set(totals), "Trial mismatch")
            positive = set(expected["called_at"])
            for mode, item in row["modes"].items():
                visible = {n for a,b in item["lines"] for n in range(a,b+1)}
                anchors = item["anchors"]
                ensure(1<=len(anchors)<=2 and set(anchors)<=visible and
                       anchors[0]==expected["rankings"][mode]["first"], "Invalid search evidence")
                totals[mode]["anchor_hits"] += bool(positive.intersection(anchors))
                totals[mode]["visible_hits"] += bool(positive.intersection(visible))
                totals[mode]["queries"] += 1
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--check-source",action="store_true")
    args=parser.parse_args()
    if args.record:
        dump_json(OUT,measure())
    if args.check_source:
        ensure(measure() == read(OUT),"Returned source windows changed")
    print(summarize(read(OUT)))
