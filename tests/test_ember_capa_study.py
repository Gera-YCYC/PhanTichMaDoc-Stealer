import json

from eval.ember_capa_study import decks, decision, materials
from stealer_agent.capa_triage import capabilities, request, select


def test_model_projection_drops_dataset_fields_even_if_added_to_a_card():
    records = capabilities([{"Capability": "Move file", "Namespace": "host-interaction/file-system/move"}], ["host-interaction"])
    records[0].update(label=1, family="dataset-only", sha256="sample-digest")
    messages, schema = request(records, len(records))
    projected = json.loads(messages[1]["content"])["records"]
    assert projected == [{"id": 1, "capability": "Move file", "namespace": "host-interaction/file-system/move"}]
    assert schema["properties"]["citations"]["items"]["enum"] == [1]


def test_invalid_citation_and_missing_evidence_never_earn_a_verdict_point():
    rows = [{"id": 7, "namespace": "communication", "capability": "send data"}]
    _, schema = request(select(rows, {}, 8, "ranked"), 1)
    def assess(citations):
        reply = json.dumps({"verdict": "malicious", "citations": citations})
        return decision({"status": "answer", "raw_response": reply, "done": True, "served_model": "test"},
                        schema, "malicious", "test")["outcome"]
    assert assess([1]) == "invalid"
    assert assess([]) == "uncited"
    assert assess([7]) == "correct"
    assert decision({"status": "no_response"}, schema, "malicious", "test")["outcome"] == "no_response"


def test_merged_study_hides_physical_record_numbers_and_keeps_disjoint_files():
    plan, model, cohort = materials("merged")
    for sample, _, cards, messages, _ in decks(plan, model, cohort):
        row_numbers = {r["line"] for r in sample["source_rows"]}
        assert all(sample["locations"][str(c["id"])]["line"] in row_numbers for c in cards)
        prompt = json.loads(messages[1]["content"])
        assert set(prompt) == {"eligible_count", "records"}
        assert prompt["records"] == cards
        assert all(set(c) == {"id", "namespace", "capability"} for c in cards)
    assert min(model["files_with_features"].values()) > 0
