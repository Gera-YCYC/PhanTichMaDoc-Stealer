"""Verify the two live compiler checks against the original standalone source release."""

import argparse
import ast
import io
import json
from hashlib import sha256
from urllib.request import urlopen
from zipfile import ZipFile

from eval.model_identity import audit
from lab_web.cases import ROOT, case, read
from stealer_agent.demo_samples import RICH_SHA256
from stealer_agent.journal import canonical, dump_json
from stealer_agent.source_verdict import PHASE, SCHEMA, opcode_request

PUBLIC = ROOT / "deliverables/real-demo-evidence/source-program-verdicts.json"
RUNS = (
    "20261128T173647_83d06ee3",
    "20261129T090455_95bd8504",
    "20261129T090931_acd8224c",
)
RELEASES = [
    (
        "rich",
        "13.4.2",
        "rich/_export_format.py",
        "8f87bc7ee54675732fa66a05ebfe489e27264caeeff3728c945d25971b6485ec",
        239407,
    ),
    (
        "pip",
        "24.0",
        "pip/_vendor/rich/_export_format.py",
        "ba0d021a166865d2265246961bec0152ff124de910c5cc39f1156ce3fa7c69dc",
        2110226,
    ),
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reference():
    data = (ROOT / "fixtures/safe/rich_reference/rich_export_format.py").read_bytes()
    require(sha256(data).hexdigest() == RICH_SHA256, "Different Rich release member")
    body = ast.parse(data).body
    for s in body:
        require(
            isinstance(s, ast.Assign)
            and len(s.targets) == 1
            and isinstance(s.targets[0], ast.Name)
            and isinstance(s.value, ast.Constant)
            and isinstance(s.value.value, str),
            "Different source behavior",
        )
    return {
        "sha256": RICH_SHA256,
        "bytes": len(data),
        "assignments": len(body),
        "expected_verdict": "benign",
        "scope": "Standalone Python execution of this member only",
    }


def check_upstream():
    for name, version, member, pin, size in RELEASES:
        with urlopen(
            f"https://pypi.org/pypi/{name}/{version}/json", timeout=25
        ) as resp:
            release = json.load(resp)
        (asset,) = [
            a
            for a in release["urls"]
            if a["digests"]["sha256"] == pin and a["filename"].endswith(".whl")
        ]
        require(
            asset["size"] == size
            and asset["url"].startswith("https://files.pythonhosted.org/"),
            "Unexpected release",
        )
        with urlopen(asset["url"], timeout=30) as resp:
            data = resp.read(size + 1)
        require(sha256(data).hexdigest() == pin and len(data) == size, "Wheel mismatch")
        with ZipFile(io.BytesIO(data)) as wheel:
            require(
                sha256(wheel.read(member)).hexdigest() == RICH_SHA256,
                "Different upstream member",
            )
        print(name, version, member, RICH_SHA256)


def collect():
    rows = []
    for run in RUNS:
        view = case(run)
        identity = audit(run)
        raw = read(ROOT / "runs" / run / "report.private.json")
        events = [
            e
            for e in map(
                json.loads,
                (ROOT / "runs" / run / "events.jsonl").read_bytes().splitlines(),
            )
            if e.get("phase") == PHASE
        ]
        exchange = None
        if events:
            ask, reply = events
            require(
                ask["event"] == "model_request"
                and reply["event"] == "model_response"
                and ask["step"] == reply["step"],
                "Unmatched source verdict exchange",
            )
            exchange = {
                "messages": ask["messages"],
                "messages_sha256": ask["messages_sha256"],
                "schema_sha256": ask["schema_sha256"],
                "raw_response": reply["metrics"]["raw_response"],
                "request_sequence": ask["sequence"],
                "response_sequence": reply["sequence"],
            }
        rows.append(
            {
                **{
                    k: identity[k]
                    for k in (
                        "run",
                        "sample_sha256",
                        "model_digest",
                        "model_id",
                        "other_config_sha256",
                        "source_sha256",
                        "journal_sha256",
                        "exposure",
                        "requests",
                        "dispatches",
                        "tool_errors",
                        "seconds",
                        "status",
                        "verdict",
                    )
                },
                "tools": raw["successful_tools"],
                "program": view["literal_module"].get("program"),
                "exchange": exchange,
            }
        )
    return {"reference": reference(), "runs": rows}


def verify(receipt):
    ref = reference()
    rows = receipt["runs"]
    require(
        receipt["reference"] == ref and tuple(r["run"] for r in rows) == RUNS,
        "Different sample or attempts",
    )
    require(
        len({r["model_digest"] for r in rows})
        == len({r["other_config_sha256"] for r in rows})
        == 1
        and len({r["journal_sha256"] for r in rows}) == len(rows),
        "Different settings or duplicate journal",
    )
    for r in rows:
        require(
            r["sample_sha256"] == RICH_SHA256
            and r["model_id"] == "case.py"
            and not any(r["exposure"].values())
            and {"identify", "python_ast"} <= set(r["tools"])
            and r["status"].startswith("completed"),
            "Unbound report",
        )
    require(
        rows[0]["program"] is None and rows[0]["exchange"] is None, "Baseline changed"
    )
    for i, r in enumerate(rows[1:], 1):
        p = r["program"]
        x = r["exchange"]
        require(
            x["request_sequence"] + 1 == x["response_sequence"]
            and json.loads(x["raw_response"]) == p["decision"]
            and x["messages_sha256"] == sha256(canonical(x["messages"])).hexdigest()
            and x["schema_sha256"] == sha256(canonical(SCHEMA)).hexdigest(),
            "Different Qwen exchange",
        )
        if i == 2:
            require(
                x["messages"]
                == opcode_request(
                    ref["bytes"], p["file_bytes"], p["stores"], p["opcode_counts"]
                ),
                "Displayed fields differ from compiler prompt",
            )
        require(
            p["method"] == f"standalone-python-literal-stores/{i}"
            and (p["stores"], p["file_bytes"]) == (ref["assignments"], ref["bytes"])
            and p["refs"][0]["line"] + 1 == p["refs"][1]["line"]
            and p["refs"][0]["output_sha256"] == p["refs"][1]["output_sha256"],
            "Inconsistent compiler observation",
        )
        confirmed = p["decision"] == {
            "scope": "whole_python_source",
            "stores": p["stores"],
            "verdict": "benign",
        }
        require(
            confirmed == (p["status"] == "confirmed")
            and r["verdict"] == ("benign" if confirmed else p["behavior_verdict"]),
            "Qwen and terminal verdict differ",
        )
    counts = rows[-1]["program"]["opcode_counts"]
    require(
        sum(counts.values()) == rows[-1]["program"]["instructions"]
        and counts["STORE_NAME"] == ref["assignments"]
        and rows[1]["program"]["bytecode_sha256"]
        == rows[2]["program"]["bytecode_sha256"],
        "Different code object",
    )
    return receipt


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--collect", action="store_true")
    cli.add_argument("--verify-private", action="store_true")
    cli.add_argument("--verify-upstream", action="store_true")
    args = cli.parse_args()
    if args.verify_upstream:
        check_upstream()
    if args.collect:
        observed = verify(collect())
        if PUBLIC.exists():
            require(observed == read(PUBLIC), "Previously published attempts changed")
        else:
            dump_json(PUBLIC, observed)
    published = verify(read(PUBLIC))
    if args.verify_private:
        require(collect() == published, "Private records differ")
    for row in published["runs"]:
        print(row["run"], row["verdict"], (row["program"] or {}).get("decision"))
