"""Score the scoped Windows component check and retain independent behavior verdicts."""
import argparse
from hashlib import sha256
import json

from lab_web.cases import ROOT, case, directory, records_for, trusted_report
from eval.model_identity import audit as audit_identity
from eval.verdict_reference import expected_verdict
from stealer_agent.component_identity import V2, assess, installed_references
from stealer_agent.demo_samples import CLEAN, registry
from stealer_agent.journal import dump_json, verify_journal

EVIDENCE = ROOT / "deliverables/real-demo-evidence"
OUT = EVIDENCE / "windows-component-study.json"
FRESH = (("clean_ms_addinprocess.bin", "windows-addin-host/1"),
         ("clean_ms_addinprocess32.bin", "windows-addin-host/1"),
         ("clean_ms_addinprocess32.bin", "windows-addin-host/2"),
         ("clean_ms_addinutil.bin", "windows-addin-host/2"))
HISTORICAL = ("20261128T030521_c76fc69a", "20261128T112458_a0bfcbd3", "20261128T132617_7af6d50a")


def read(path):
    return json.loads(path.read_bytes())


def verify_browser(browser, run, proof, exported):
    opened = [{"eid": r["eid"], "lines": list(range(r["line"], r["end"] + 1)),
               "output_sha256": r["output_sha256"]} for r in proof["refs"]]
    if (browser["run"] != run or browser["status"] != proof["status"] or browser["external"] or browser["errors"]
            or browser["screens"] != [{"width": w, "refs": opened} for w in (390, 1360)]):
        raise ValueError("Tọa độ mở bằng trình duyệt khác nguồn.")
    question = browser["question"]
    if bool(question) != (proof["status"] == "verified_component"):
        raise ValueError("Chưa kiểm câu hỏi verdict theo kết luận của lượt.")
    if question:
        matching = [q for q in exported["questions"] if q["id"] == question["journal"]]
        if (len(matching) != 1 or matching[0]["topic"] != "verdict" or matching[0]["status"] != "answered"
                or matching[0]["source_refs"] != len(opened) or not opened or question["ref"] != opened[0]):
            raise ValueError("Câu hỏi trên trình duyệt khác biên bản vấn đáp.")


def collect(runs):
    refs = installed_references()
    if not refs:
        raise ValueError("Cần một máy có tham chiếu catalog đã xác minh để chạy lại phép đo.")
    rows = []
    for run in (*runs, *HISTORICAL):
        report = trusted_report(run)
        log = directory(run) / "events.jsonl"
        verify_journal(log)
        exported = read(EVIDENCE / f"web-{run}.json")
        if exported["journal_sha256"] != sha256(log.read_bytes()).hexdigest():
            raise ValueError("Biên bản khác nhật ký tại máy.")
        sample = report["sample"]
        view = case(run)
        identity = None
        if run in HISTORICAL:
            # All three locked historical samples lie outside the reference profile.
            # Do not substitute a simulated reply if a later reference set changes.
            def no_model(*_):
                raise ValueError("Phép phát lại cần một phản hồi Qwen mới.")
            proof = assess(report["analysis"], records_for(run), report["file_facts"], refs, no_model, method=V2)
            if proof["status"] != "no_reference_match":
                raise ValueError("Phạm vi bản tham chiếu đã đổi.")
            browser = None
        else:
            proof = view["component_assessment"]
            if proof.get("reference") and proof["reference"] not in refs:
                raise ValueError("Tham chiếu trên máy đã đổi sau lượt chạy.")
            browser = read(ROOT / "evidence/local" / f"component-web-{run}.json")
            verify_browser(browser, run, proof, exported)
            identity = audit_identity(run)
            q = browser["question"]
            if q:
                path = directory(run)/"questions"/q["journal"]/"events.jsonl"
                verify_journal(path)
                events = [json.loads(line) for line in path.read_bytes().splitlines()]
                if (events[0]["run"] != run or events[0]["model"] != report["model"]["digest"]
                        or events[-1]["event"] != "answered" or events[-1]["answer"]["refs"] != proof["refs"]):
                    raise ValueError("Câu trả lời vấn đáp khác hồ sơ.")
        rows.append({"run":run, "sample":sample, "sha256":report["sample_sha256"],
                     "journal_sha256":exported["journal_sha256"], "behavior":proof["behavior_verdict"],
                     "final":view["verdict"], "status":proof["status"], "method":proof["method"], "browser":browser,
                     "identity":identity, "mode":"replay" if run in HISTORICAL else "live"})
    return rows


def score(rows):
    live = [r for r in rows if r["mode"] == "live"]
    historical = [r for r in rows if r["mode"] == "replay"]
    if ([(r["sample"], r["method"]) for r in live] != list(FRESH) or tuple(r["run"] for r in historical) != HISTORICAL
            or len(rows) != len(live)+len(historical) or len({r["run"] for r in rows}) != len(rows)):
        raise ValueError("Bộ mẫu hoặc loại phép đo khác thiết kế.")
    manifest = registry(ROOT)
    for r in rows:
        export = read(EVIDENCE / f"web-{r['run']}.json")
        if ((r["sample"], r["sha256"], r["journal_sha256"], r["final"]) !=
                (export["sample"], export["sha256"], export["journal_sha256"], export["verdict"])
                or r["sha256"] != manifest[r["sample"]]["sha256"]):
            raise ValueError("Kết quả khác hồ sơ hoặc danh mục đã ghim.")
        if r["mode"] == "live":
            proof = export["component_assessment"]
            if (r["status"], r["behavior"], r["method"]) != (proof["status"], proof["behavior_verdict"], proof["method"]):
                raise ValueError("Sai phép kiểm thành phần trong lượt thật.")
            ident = r["identity"]
            if (not export["status"].startswith("completed_") or not ident["neutral_id"]
                    or any(ident["exposure"].values()) or ident["observations"] != ident["dispatches"]
                    or ident["requests"] != ident["responses"] or ident["model_id"] != "case.bin"
                    or sum(ident["phases"].values()) != ident["requests"]
                    or (ident["run"], ident["journal_sha256"], ident["sample_sha256"], ident["model_digest"],
                        ident["responses"], ident["dispatches"], ident["seconds"], ident["verdict"]) !=
                       (r["run"], r["journal_sha256"], r["sha256"], export["model_digest"], export["metrics"]["model_calls"],
                        export["metrics"]["tool_calls"], export["metrics"]["elapsed_s"], r["final"])):
                raise ValueError("Số lần gọi Qwen hoặc VM khác biên bản gốc.")
            verify_browser(r["browser"], r["run"], proof, export)
        elif (r["status"] != "no_reference_match" or r["final"] != r["behavior"] or r["identity"] is not None
              or r["browser"] is not None or manifest[r["sample"]]["evidence_kind"] == CLEAN):
            raise ValueError("Phát lại đã đổi verdict ngoài phạm vi.")
    def tally(group):
        expected = [expected_verdict(ROOT, r["sha256"]) for r in group]
        if None in expected:
            raise ValueError("Bộ đối chứng này cần nhãn tham chiếu cho mọi tệp.")
        return {"n":len(group), "behavior_correct":sum(r["behavior"] == label for r,label in zip(group,expected)),
                "final_correct":sum(r["final"] == label for r,label in zip(group,expected))}
    return {"live_v1":tally(live[:2]), "live_v2":tally(live[2:]), "outside_profile_replay":tally(historical)}


def web_results():
    from eval.component_choices import OUT as choices_file, score as score_choices
    rows = read(OUT)
    scores = score(rows)
    displayed = [{k: r[k] for k in ("run", "sample", "method", "behavior", "final")} for r in rows if r["mode"] == "live"]
    return {"scores": scores, "live": displayed,
            "choices":score_choices(read(choices_file)) if choices_file.is_file() else None}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--collect", nargs=4, metavar=("ADDIN", "ADDIN32", "ADDIN32_REVIEW", "UTILITY"))
    p.add_argument("--verify-live", action="store_true")
    opts = p.parse_args()
    if opts.collect:
        data = collect(opts.collect)
        score(data)
        dump_json(OUT, data)
    rows = read(OUT)
    if opts.verify_live and collect([r["run"] for r in rows if r["mode"] == "live"]) != rows:
        raise ValueError("Phát lại trên máy khác biên bản đã xuất.")
    print(json.dumps(score(rows)))
