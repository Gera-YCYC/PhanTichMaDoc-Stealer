"""Present reproducible ranker results and run a CPU training job in the local lab."""
from time import perf_counter
from uuid import uuid4
from collections import Counter, defaultdict

from stealer_agent.journal import dump_json, utc_now
from training.call_ranking import DATA, DEPLOYED, ORIGINAL, PLAN, RESULT, ROOT
from training.call_ranking import digest, ensure, equivalent, experiment, read, summarize
from training.call_windows import OUT as WINDOWS, summarize as window_scores

PIP_COMMIT = "ef78c129b1a966dbbbdb8ebfffc43723e89110d1"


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
    return {"sources":sources, "test":data["clean_test"], "windows":window_scores(read(WINDOWS)),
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
