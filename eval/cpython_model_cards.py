"""Ask local Qwen once per newly recognized CPython site. Keep transport and model failures."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from eval.cpython_class_study import PUBLIC as SITES, ROOT, score
from stealer_agent.bytecode_classes import agree, question
from stealer_agent.class_projection import project
from stealer_agent.journal import canonical, dump_json, utc_now
from stealer_agent.transport import OllamaClient, TransportError

PUBLIC = SITES.with_name("cpython-class-model.json")
FOCUSED = SITES.with_name("cpython-class-model-focused.json")
CONFIG = ROOT / "config/host.web.example.json"


def requests(data, arm):
    if arm not in {"window","builder"}:
        raise ValueError("Unknown projection")
    score(data)
    for module in data["modules"]:
        for row in module.get("sites", []):
            if "window" not in row:
                continue
            window = row["window"]
            first, lines = window["first"], window["lines"]
            prompt, schema = question(row["candidate"])
            end = first+len(lines)-1
            source = [{"line":i,"text":text} for i,text in enumerate(lines,first)]
            if arm == "builder":
                first,end = row["candidate"]["first"],row["candidate"]["last"]
            payload,_ = project(source,first,end,"K1",row["line"],"measured_call_offset")
            messages = [{"role":"system","content":prompt},
                        {"role":"user","content":json.dumps(payload,ensure_ascii=False)}]
            key = {"module":module["module"], "output_sha256":module["output_sha256"], "line":row["line"],
                   "messages_sha256":sha256(canonical(messages)).hexdigest(),
                   "schema_sha256":sha256(canonical(schema)).hexdigest()}
            yield key, messages, schema, row


def collect(output, arm):
    if output.exists():
        raise ValueError("Choose a new output file to preserve previous attempts")
    config = json.loads(CONFIG.read_bytes())
    client = OllamaClient(config)
    identity = client.inspect()
    report = {"started":utc_now(), "arm":arm, "model":identity["tag"], "digest":identity["digest"],
              "ollama_version":identity["ollama_version"], "config_sha256":sha256(CONFIG.read_bytes()).hexdigest(),
              "sites_sha256":sha256(SITES.read_bytes()).hexdigest(), "rows":[]}
    dump_json(output,report)
    for key, messages, schema, _ in requests(json.loads(SITES.read_bytes()),arm):
        attempt = dict(key)
        try:
            answer, metrics = client.chat(messages,schema)
            attempt.update(answer=answer, metrics=metrics)
        except TransportError as exc:
            attempt["error"] = str(exc)
        report["rows"].append(attempt)
        dump_json(output,report)
    return report


def verify(report, sites):
    config = json.loads(CONFIG.read_bytes())
    identity = json.loads((ROOT/"eval/corpora/instaloader-repeat-v1.json").read_bytes())["model_digest"]
    if (report["model"] != config["model"] or report["digest"] != identity or
            report["config_sha256"] != sha256(CONFIG.read_bytes()).hexdigest() or
            report["sites_sha256"] != sha256(SITES.read_bytes()).hexdigest()):
        raise ValueError("Model, configuration or reply corpus differs")
    replies = []
    arm = report.get("arm","window")
    for recorded, (key, _, _, row) in zip(report["rows"],requests(sites,arm),strict=True):
        if any(recorded.get(k) != v for k,v in key.items()):
            raise ValueError("Different input to the model")
        expected = row["expected"]
        answer = recorded.get("answer")
        if "error" not in recorded:
            try:
                parsed = json.loads(recorded["metrics"]["raw_response"])
            except ValueError:
                parsed = None
            if (isinstance(parsed,dict) and parsed != answer or
                    not isinstance(parsed,dict) and not (isinstance(answer,dict) and "_parse_error" in answer)):
                raise ValueError("Recorded answer differs from Ollama response")
        valid = bool(answer and agree(answer,row["candidate"]))
        exact = expected["kind"] == "class" and answer == {
            "relation":"class_definition","class_name":expected["name"],"base_names":expected["bases"]}
        replies.append({"module":key["module"],"line":key["line"],"source_line":row["position"][0],
                        "class":expected.get("name"),"source_match":exact,"checker_accepts":valid,
                        "answer":answer,"error":recorded.get("error")})
    return {"model":report["model"],"arm":arm,"total":len(replies),"source_matches":sum(r["source_match"] for r in replies),
            "errors":sum(bool(r["error"]) for r in replies),"rows":replies}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect",type=Path,metavar="NEW_JSON")
    parser.add_argument("--arm",choices=["window","builder"],default="window")
    args = parser.parse_args()
    data = collect(args.collect,args.arm) if args.collect else json.loads((FOCUSED if args.arm=="builder" else PUBLIC).read_bytes())
    outcome = verify(data,json.loads(SITES.read_bytes()))
    if outcome["arm"] != args.arm:
        raise ValueError("Different model projection")
    print(json.dumps(outcome,indent=2))
