"""Exercise reference authoring and import on real journals with disposable grading storage."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from eval.bytecode_review import COMMIT, SOURCE_SHA, source_facts
from lab_web import grading
from lab_web.server import Handler
from stealer_agent.journal import dump_json


def main():
    from hashlib import sha256
    source = ROOT / "private/clean-challenge/instaloader-4.14.2-main-source.txt"
    facts = source_facts(source.read_bytes())
    release = json.loads((ROOT / "eval/corpora/release-controls-v1.json").read_bytes())
    comparison = json.loads((ROOT / "deliverables/real-demo-evidence/instaloader-repeat.json").read_bytes())
    run = comparison["attempts"][0]["run"]
    sample = next(s for s in release["samples"].values() if s["product"]=="Instaloader 4.14.2")
    doc = {"format":"stealerlab-reference/1", "sample_sha256":sample["sha256"],
           "reviewer":"Kiểm thử nhập liệu tự động", "scope":"Khai báo lớp trong entry của bản phát hành 4.14.2",
           "expected_verdict":sample["expected_verdict"], "verdict_source":sample["source"],
           "units":[{"id":"U1", "kind":"observation", "proposition":"ExitCode kế thừa IntEnum.",
                     "source":f"instaloader/__main__.py @ {COMMIT}, dòng {facts['class_lines']['ExitCode']}"}]}
    from stealer_agent.journal import canonical
    before = grading.DB
    with TemporaryDirectory(prefix="reference-check-") as tmp, ThreadingHTTPServer(("127.0.0.1",0), Handler) as server:
        grading.DB = Path(tmp)/"review.sqlite3"
        server.history_only = True
        worker = Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            env = {**os.environ, "REFERENCE_CHECK_PORT":str(server.server_port),
                   "REFERENCE_CHECK_INPUT":json.dumps({"run":run,"document":doc})}
            done = subprocess.run(["node","scripts/verify_reference_web.mjs"], cwd=ROOT, env=env,
                                  capture_output=True, text=True, encoding="utf8")
            if done.returncode:
                raise RuntimeError(done.stderr[-2500:])
            receipt = json.loads(done.stdout)
            local = grading.load_sheet(run,"final")
            digest = sha256(canonical(doc)).hexdigest()
            if (local["score"] is not None or local["revision"] != 1 or receipt["sha256"] != digest
                    or local["form"]["reference_set"] != {"document":doc,"sha256":digest,"mapping":{}}
                    or local["form"]["missed_ground_truth_items"]
                    or any(r["label"] is not None for r in local["form"]["claims"])):
                raise ValueError("The draft differs from the extracted release reference")
        finally:
            server.shutdown()
            worker.join()
            grading.DB = before
    result = {**receipt, "run":run,"sample_sha256":doc["sample_sha256"],"source_sha256":SOURCE_SHA,
              "journal_sha256":sha256((ROOT/"runs"/run/"events.jsonl").read_bytes()).hexdigest(),
              "journal_tip":local["form"]["journal_tip"],"pending_units":1,"human_labels_saved":0,
              "score":None,"scope":"Software verification on a known release, disposable review database."}
    dump_json(ROOT/"deliverables/real-demo-evidence/reference-import-check.json",result)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
