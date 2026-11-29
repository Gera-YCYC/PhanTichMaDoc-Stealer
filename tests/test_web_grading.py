"""Software regressions for human worksheet editing and scoring, separate from course grades."""
from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor

import pytest

from lab_web import grading


@pytest.fixture
def sheet(tmp_path, monkeypatch):
    source = {"worksheet_version":1, "dataset_origin":"unit-test", "stage":"final",
              "run_id":"example", "sample_sha256":"a"*64, "journal_tip":"tip", "claims":[
                  {"sample_sha256":"a"*64,"claim_key":"C1","kind":"ioc","agent_claim":"software test",
                   "label":None,"grounded":None,"reviewer":"","truth_reference":""}],
              "verdicts":[{"sample_sha256":"a"*64,"predicted":"inconclusive","expected":None,"truth_reference":""}],
              "reference_review":{"complete":False,"reviewer":"","truth_reference":""},"missed_ground_truth_items":[]}
    monkeypatch.setattr(grading, "verified_source", lambda run,stage:deepcopy(source))
    monkeypatch.setattr(grading, "DB", tmp_path/"private"/"web.sqlite3")
    return {"run":"example","stage":"final","tip":"tip","revision":0,
            "edits":{"claims":{}, "missed":[], "reference":source["reference_review"],
                     "verdict":{"expected":None,"truth_reference":""}}}


def test_blank_draft_is_not_a_grade_and_save_is_retryable(sheet):
    assert grading.load_sheet("example","final")["score"] is None
    assert not grading.DB.exists()
    result = grading.save_sheet(sheet)
    assert result["revision"] == 1 and result["score"] is None
    assert grading.save_sheet(sheet) == result == grading.load_sheet("example","final")


def test_two_writers_cannot_overwrite_each_other(sheet):
    def write(tag):
        data = deepcopy(sheet)
        data["edits"]["claims"]["C1"] = {"actual":tag}
        try:
            return grading.save_sheet(data)["revision"]
        except ValueError as err:
            assert "cửa sổ khác" in str(err)
            return 0
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(write, ["editor-1","editor-2"])) == [0,1]


def test_grade_preserves_reference_and_omissions(sheet):
    e = sheet["edits"]
    reviewer = {"reviewer":"test-only","truth_reference":"test-only"}
    e["claims"]["C1"] = {**reviewer,"label":"correct","grounded":True,"actual":"test observation"}
    e["missed"].append({**reviewer,"actual":"test omission","kind":"attack","claim_key":"M1"})
    e["verdict"].update(expected="malicious",truth_reference="test-only")
    assert grading.save_sheet(sheet)["score"] is None
    sheet["revision"] = 1
    e["reference"].update(complete=True, **reviewer)
    saved = grading.save_sheet(sheet)
    assert saved["score"]["metrics"]["recall"] == .5
    assert saved["score"]["metrics"]["verdict_accuracy"] == 0
    assert saved["score"]["by_kind"]["attack"]["counts"]["missed"] == 1
    assert saved["score"]["by_kind"]["behavior"]["metrics"]["f1"] is None


@pytest.mark.parametrize("bad",["sample","claim","citation","duplicate","verdict"])
def test_reject_foreign_or_edited_source(sheet, bad):
    if bad == "sample":
        sheet["tip"] = "other"
    elif bad == "claim":
        sheet["edits"]["claims"]["C10"] = {}
    elif bad == "citation":
        sheet["edits"]["claims"]["C1"] = {"citations":[]}
    elif bad == "duplicate":
        sheet["edits"]["missed"] = [{"actual":"","reviewer":"","truth_reference":"","kind":"ioc","claim_key":"C1"}]
    else:
        sheet["edits"]["verdict"]["predicted"] = "benign"
    with pytest.raises(ValueError):
        grading.save_sheet(sheet)
    assert not grading.DB.exists()


def test_batch_scores_all_selected_samples_or_leaves_score_pending(sheet):
    from eval.review_batch import pool
    form = grading.load_sheet("example","final")["form"]
    first = {"run_id":form["run_id"], "sample_sha256":form["sample_sha256"], "model":{"digest":"model"},
             "source_manifest_sha256":"version","config_sha256_excluding_sample":"settings"}
    reviewer = {"reviewer":"test-only","truth_reference":"test-only"}
    form["claims"][0].update(**reviewer, label="correct",grounded=True)
    form["verdicts"][0].update(expected="malicious",truth_reference="test-only")
    form["reference_review"].update(**reviewer, complete=True)
    a = (first, {"form":form, "score":grading.grade(form, form), "revision":1})
    report2 = deepcopy(form)
    report2.update(run_id="other",sample_sha256="b"*64)
    report2["claims"][0].update(sample_sha256="b"*64, label="unsupported", grounded=False)
    report2["verdicts"][0].update(sample_sha256="b"*64, predicted="benign",expected="benign")
    report2["missed_ground_truth_items"] = [{**reviewer,"sample_sha256":"b"*64,"kind":"ioc","claim_key":"M1"}]
    b = ({**first,"run_id":"other","sample_sha256":"b"*64}, {"form":report2,"score":None,"revision":2})
    assert pool([a,b])["score"] is None
    b[1]["score"] = grading.grade(report2,report2)
    batch = pool([a,b])
    for key in ("precision","recall","f1","verdict_accuracy","hallucination_rate"):
        assert batch["score"]["metrics"][key] == .5
        assert batch["meets_target_on_selected_samples"][key] is False
    with pytest.raises(ValueError):
        pool([a,a])
    b[0]["source_manifest_sha256"] = "another-version"
    assert pool([a,b])["score"] is None


def test_published_browser_receipt_matches_the_six_real_worksheets():
    import json
    from lab_web.cases import ROOT
    base = ROOT / "deliverables/real-demo-evidence"
    source = json.loads((base/"run-worksheets.json").read_bytes())
    browser = json.loads((base/"web-worksheet-check.json").read_bytes())
    forms = {(r["run_id"],r["stage"]):r for r in source["forms"]}
    checked = {(r["run"],r["stage"]):r for r in browser["checks"]}
    assert checked.keys() == forms.keys() and len(checked) == 6
    for key, row in checked.items():
        for field in ("report_sha256","journal_tip","claims"):
            assert row[field] == forms[key][field]
        assert row["widths"] == [390,1360] and not row["has_grade"]
    batch = browser["batch"]
    assert {c["run"] for c in batch["cases"]} == {run for run,stage in checked}
    assert batch["same_model_source_config"] and batch["reviewed"] == 0
    assert batch["score"] is None and batch["meets_target_on_selected_samples"] is None
    assert not browser["errors"] and not browser["persisted"]["has_grade"]


def locked_edits(sheet):
    from hashlib import sha256
    from stealer_agent.journal import canonical

    doc = {"format":"stealerlab-reference/1", "sample_sha256":"a"*64, "reviewer":"test-author",
           "scope":"test scope", "expected_verdict":"benign","verdict_source":"reference A",
           "units":[{"id":"U1","kind":"ioc","proposition":"first test finding","source":"line 1"},
                    {"id":"U2","kind":"behavior","proposition":"second test finding","source":"line 2"}]}
    link = {"sha256":sha256(canonical(doc)).hexdigest(),"document":doc,"mapping":{}}
    ed = sheet["edits"]
    ed["reference_set"] = link
    ed["reference"].update(complete=True, reviewer="test-grader")
    ed["claims"]["C1"] = {"label":"correct","grounded":True,"actual":"test","truth_reference":"line 1","reviewer":"test-grader"}
    return link


def test_lock_counts_each_unit_and_retains_pending(sheet):
    link = locked_edits(sheet)
    pending = grading.save_sheet(sheet)
    assert pending["score"] is None and "0/2" in pending["pending"]
    sheet["revision"] = pending["revision"]
    link["mapping"].update(U1="C1",U2="missed")
    saved = grading.save_sheet(sheet)
    assert saved == grading.load_sheet(sheet["run"],sheet["stage"])
    score, form = saved["score"], saved["form"]
    assert score["reference_coverage"] == {"sha256":link["sha256"],"total":2,"covered":1,"missed":1,"ratio":.5}
    assert form["missed_ground_truth_items"][0]["actual"] == link["document"]["units"][1]["proposition"]
    assert form["verdicts"][0]["expected"] == "benign"
    original = deepcopy(form)
    form["missed_ground_truth_items"].clear()
    with pytest.raises(ValueError,match="bỏ sót"):
        grading.grade(form,original)
    del sheet["edits"]["reference_set"]
    sheet["revision"] = saved["revision"]
    with pytest.raises(ValueError,match="đã gắn"):
        grading.save_sheet(sheet)


@pytest.mark.parametrize("change", ["altered", "other_sample", "nonexistent_claim", "unverified_claim"])
def test_locked_reference_checks_its_source_and_mapping(sheet,change):
    link = locked_edits(sheet)
    link["mapping"].update(U1="C1",U2="missed")
    if change == "unverified_claim":
        sheet["edits"]["claims"]["C1"].update(label="incorrect",grounded=False)
        assert grading.save_sheet(sheet)["score"] is None
        return
    if change == "altered":
        link["document"]["units"][0]["source"] = "changed"
    elif change == "other_sample":
        link["document"]["sample_sha256"] = "b"*64
    else:
        link["mapping"]["U1"] = "C99"
    with pytest.raises(ValueError):
        grading.save_sheet(sheet)
    assert not grading.DB.exists()


def test_verdict_only_reference_cannot_yield_full_recall(sheet):
    from hashlib import sha256
    from stealer_agent.journal import canonical
    link = locked_edits(sheet)
    link["document"]["units"] = []
    link["sha256"] = sha256(canonical(link["document"])).hexdigest()
    saved = grading.save_sheet(sheet)
    assert saved["score"] is None and "chỉ chốt nhãn" in saved["pending"]
    assert saved["form"]["verdicts"][0]["expected"] == "benign"


def test_author_page_receipt_matches_real_control_without_human_grade():
    import json
    from eval.bytecode_review import SOURCE_SHA
    from lab_web.cases import ROOT
    folder = ROOT/"deliverables/real-demo-evidence"
    imported = json.loads((folder/"reference-import-check.json").read_bytes())
    case = json.loads((folder/f"web-{imported['run']}.json").read_bytes())
    assert (imported["journal_sha256"], imported["sample_sha256"]) == (case["journal_sha256"], case["sha256"])
    assert imported["source_sha256"] == SOURCE_SHA
    assert imported["author_api_requests"] == [] and imported["errors"] == []
    assert imported["wrong_digest_rejected"] and imported["draft_reloaded"]
    assert imported["human_labels_saved"] == 0 and imported["score"] is None
