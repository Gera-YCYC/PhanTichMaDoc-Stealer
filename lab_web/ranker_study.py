"""Present reproducible ranker results and run a CPU training job in the local lab."""
from time import perf_counter
from uuid import uuid4
from collections import Counter, defaultdict
import subprocess
import sys

from stealer_agent.journal import dump_json, utc_now
from training.call_ranking import DATA, DEPLOYED, ORIGINAL, PLAN, RESULT, ROOT
from training.call_ranking import digest, ensure, equivalent, experiment, read, summarize
from training.call_windows import OUT as WINDOWS, summarize as window_scores

PIP_COMMIT = "ef78c129b1a966dbbbdb8ebfffc43723e89110d1"


def source_study():
    """Verify the published result independently of the small interactive experiment."""
    from training.source_ranker import OUT, PLAN as source_plan, DATA as numeric_rows, sha_file

    status = read(ROOT / "training/status.json")["source_ranker_experiment"]
    receipt = OUT / "receipt.json"
    ensure(sha_file(receipt) == status["receipt_sha256"], "Biên nhận 10.000 tệp khác bản đã chốt.")
    study = read(receipt)
    inputs = [(source_plan, "plan_sha256"), (numeric_rows, "rows_sha256"), (DEPLOYED, "deployed_sha256"),
              (OUT / "model.json", "model_sha256"), (OUT / "loss.json", "loss_sha256")]
    ensure(all(sha_file(path) == study[key] for path, key in inputs),
           "Dữ liệu hoặc trọng số của thí nghiệm 10.000 tệp đã thay đổi.")
    ensure(all(sha_file(ROOT / name) == value for name, value in study["source_sha256"].items()),
           "Mã huấn luyện khác phiên bản dùng cho biên nhận.")
    return study


def consensus_study(study):
    """Only serve the checked receipt. Reproduction runs separately from the web request."""
    from eval.ranker_consensus import OUTPUT, provenance

    status = read(ROOT / "training/status.json")["source_ranker_experiment"]
    ensure(digest(OUTPUT.read_bytes()) == status["consensus_receipt_sha256"],
           "Biên nhận so sánh ba cách chọn chứng cứ đã thay đổi.")
    result = read(OUTPUT)
    ensure(result["inputs"] == provenance(study), "Cần tính lại kết quả với phiên bản hiện tại.")
    return {"clean": result["clean"], "cases": result["cases"]}


def verify_source_training():
    """Run the same locked, offline CPU reproduction as the command documented for the team."""
    study = source_study()
    started = utc_now()
    start = perf_counter()
    try:
        result = subprocess.run(
            [sys.executable, "-m", "training.source_ranker"], cwd=ROOT, timeout=900,
            capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Quá 15 phút khi train lại. Chưa thể xác nhận kết quả.") from exc
    ensure(result.returncode == 0, "Train lại chưa khớp. Chạy python -m training.source_ranker để xem chi tiết.")
    ensure(study == source_study(), "Hồ sơ thay đổi trong khi huấn luyện.")
    run = uuid4().hex
    record = {"run": run, "started_at": started, "seconds": round(perf_counter() - start, 2),
              "command": "python -m training.source_ranker", "matches_published": True,
              "receipt_sha256": read(ROOT / "training/status.json")["source_ranker_experiment"]["receipt_sha256"],
              "test": study["metrics"]["test"]["all"], "qwen_weights_updated": False, "candidate_deployed": False}
    dump_json(ROOT / "private/web-source-ranker" / run / "verification.json", record)
    return record


def public_study():
    data = read(RESULT)
    ensure(data["plan_sha256"] == digest(PLAN.read_bytes()) and data["deployed_sha256"] == digest(DEPLOYED.read_bytes()),
           "Hồ sơ đối chứng khác phiên bản đã chốt.")
    sources = []
    held = []
    for spec in read(PLAN)["sources"]:
        key = spec["id"]
        trials = data["trials"][key]
        if spec["split"] != "test":
            continue
        ensure(equivalent(summarize(trials), data["by_source"][key]), "Điểm truy vấn khác hồ sơ đã chốt.")
        if "member" in spec:
            url = "https://github.com/pypa/pip/blob/" + PIP_COMMIT + "/src/" + spec["member"]
        else:
            owner, repo, commit, path = spec["url"].removeprefix("https://raw.githubusercontent.com/").split("/",3)
            url = f"https://github.com/{owner}/{repo}/blob/{commit}/{path}"
        sources.append({"id":key, "package":spec["package"], "sha256":spec["sha256"], "url":url,
                        "score":data["by_source"][key], "trials":trials})
        held.extend(trials)
    ensure(equivalent(summarize(held), data["clean_test"]), "Điểm gộp không khớp.")
    try:
        source_result = source_study()
    except (ValueError, OSError, KeyError, TypeError):
        source_result = None
    try:
        comparison = consensus_study(source_result) if source_result else None
    except (ValueError, OSError, KeyError, TypeError, ImportError):
        comparison = None
    return {"source_study": source_result, "consensus": comparison,
            "sources":sources, "test":data["clean_test"], "windows":window_scores(read(WINDOWS)),
            "original_train":data["original_training_rows"],
            "extra_train":data["additional_training_rows"], "test_rows":data["test_rows"],
            "epochs":data["fit"]["epochs"], "line_overlap":data["shared_query_and_line_hashes"]}


def train_candidate():
    start = perf_counter()
    started_at = utc_now()
    run_id = uuid4().hex
    result = experiment(read(DATA))
    expected = read(RESULT)
    ensure(equivalent(result, expected), "Kết quả train khác biên bản công bố. Kiểm tra lại dữ liệu và mã train.")
    out = ROOT / "private/web-ranker-demo" / run_id
    out.mkdir(parents=True, exist_ok=False)
    dump_json(out/"candidate.json", result["candidate"])
    dump_json(out/"loss.json", result["train_loss"])
    receipt = {"run":run_id, "started_at":started_at, "seconds":round(perf_counter()-start,4),
               "epochs":result["fit"]["epochs"], "fit":result["fit"], "cpu":True, "qwen_weights_updated":False,
               "candidate_deployed":False, "matches_published":True,
               "plan_sha256":result["plan_sha256"], "original_corpus_sha256":digest(ORIGINAL.read_bytes()),
               "public_corpus_sha256":digest(DATA.read_bytes()), "numeric_rows_sha256":result["source_rows_sha256"],
               "trainer_sha256":digest((ROOT/"training/train_ranker.py").read_bytes()),
               "experiment_code_sha256":digest((ROOT/"training/call_ranking.py").read_bytes()),
               "model_sha256":digest((out/"candidate.json").read_bytes()), "loss_sha256":digest((out/"loss.json").read_bytes()),
               "loss_start":result["train_loss"][0], "loss_end":result["train_loss"][-1],
               "test":result["clean_test"], "deployed_sha256":result["deployed_sha256"]}
    dump_json(out/"receipt.json", receipt)
    return receipt


def feedback_plan():
    path = ROOT / "private/web-ranker/splits.json"
    return read(path) if path.is_file() else {}


def feedback_status():
    from training.build_web_dataset import feedback_rows, split_assignments
    splits = split_assignments(read(ORIGINAL)["rows"], feedback_plan())
    votes = defaultdict(set)
    for _, row in feedback_rows(ROOT/"evidence/local/web-feedback"):
        key = (row["sample_sha256"],row["output_sha256"],row["line"],row["retrieval"]["query"])
        votes[key].add(row["judgment"]=="supports")
    counts = Counter(splits.get(key[0],"unassigned") for key in votes)
    conflicts = sum(len(labels)>1 for labels in votes.values())
    return {"counts":{k:counts[k] for k in ("train","validation","test","unassigned")},
            "unassigned_samples":sorted({key[0] for key in votes if key[0] not in splits}), "conflicts":conflicts,
            "can_train":bool(counts["train"] and not conflicts and not counts["unassigned"]),
            "sample_splits":splits}


def train_feedback():
    from training.train_web_ranker import fit_feedback
    ensure(feedback_status()["can_train"], "Cần nhãn train có phân tập và đã giải quyết mâu thuẫn.")
    path = fit_feedback(feedback_plan())
    receipt = read(path)
    return {"run":path.parent.name,"epochs":receipt["epochs"],"per_split":receipt["reviewed_per_split"],
            "scores":receipt["reviewed_subset_scores"],"model_sha256":receipt["candidate_sha256"]}
