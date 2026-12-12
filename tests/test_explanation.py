"""Explanation fidelity, immutable results, missing data and provenance."""
from copy import deepcopy

import pytest

from app import create_app
from services.explanation import ExplanationService, term_args
from services.prolog import PrologUnavailableError


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": tmp_path / "explanation.sqlite3"})


def observation(symptom, state="present", **metadata):
    return {"symptom_id": symptom, "state": state, **metadata}


def lab(**patch):
    return {"test_id": "sars_cov2_naat", "analyte_id": "sars_cov_2",
            "specimen": "respiratory_swab", "workflow": "completed", "value": "detected",
            "quality": "valid", "timing": "reviewed", **patch}


def explain(app, payload):
    diagnosis = app.extensions["diagnosis_service"]
    result = diagnosis.diagnose(payload)
    original = deepcopy(result.to_dict())
    explanation = app.extensions["explanation_service"].explain(
        result, payload, diagnosis.prolog.knowledge_fingerprint())
    assert result.to_dict() == original
    return original, explanation


def hypothesis(explanation, disease="influenza"):
    return next(h for h in explanation["hypotheses"] if h["disease_id"] == disease)


def test_empty_rating_is_not_presented_as_supported(app):
    result, explanation = explain(app, {})
    assert explanation["status"] == "insufficient_data"
    assert explanation["chain"] == []
    assert len(explanation["hypotheses"]) == len(result["ranking"]) == 15
    for h in explanation["hypotheses"]:
        assert h["score"]["value"] is None
        assert not h["supporting"] and not h["contradicting"]
        assert h["missing"]
        assert "само по себе не подтверждает" in h["why"][0]
        assert "candidate" in h["why"][1]
    assert explanation["input_completeness"]["known"] == 0
    assert "не является клинической вероятностью" in explanation["limitations"][0]


@pytest.mark.parametrize("state,section", [("present", "supporting"), ("absent", "contradicting"), ("unknown", "missing")])
def test_states_are_projected_without_guessing(app, state, section):
    result, explanation = explain(app, {"observations": [observation("fever", state)]})
    h = hypothesis(explanation)
    row = next(r for r in h[section] if r["symptom_id"] == "fever")
    assert row["state"] == state
    assert row["sources"][0]["assertion_id"] == "sym_influenza_fever"
    source = row["sources"][0]["sources"][0]
    assert source["id"] == "s01"
    assert source["url"] == "https://www.cdc.gov/flu/hcp/clinical-signs/index.html"
    original = next(r for r in result["ranking"] if r["disease"] == "influenza")
    assert row["raw"] in original[section]


@pytest.mark.parametrize("observations", [
    [observation("cough")],
    [observation("cough", "absent"), observation("fever")],
    [observation("dry_cough"), observation("cough")],
    [observation("dry_cough"), observation("cough", "absent")],
    [observation("cough"), observation("cough", "absent")],
    [observation("cough"), observation("cough")],
])
def test_decomposition_exactly_reconciles_report(app, observations):
    result, explanation = explain(app, {"observations": observations})
    for raw, h in zip(result["ranking"], explanation["hypotheses"]):
        score = h["score"]
        assert score["value"] == raw["score"]
        assert score["coverage"] == raw["coverage"]
        for component, group in zip(raw["components"], score["groups"]):
            a = term_args(component)
            assert group["contribution"] == a[2]
            assert sum(f["group_contribution"] for f in group["features"]) == pytest.approx(a[2])
            assert [f["raw"] for f in group["features"]] == a[4]
        if raw["score"] is not None:
            assert sum(f["score_contribution"] for g in score["groups"] for f in g["features"]) == pytest.approx(raw["score"])


def test_conflict_and_unknown_never_become_negative_evidence(app):
    _, explanation = explain(app, {"observations": [observation("cough"), observation("cough", "absent")]})
    h = hypothesis(explanation)
    assert any(r["symptom_id"] == "cough" for r in h["conflicts"])
    assert not any(r["symptom_id"] == "cough" for r in h["contradicting"])
    group = next(g for g in h["score"]["groups"] if g["group_id"] == "cough_group")
    assert not group["features"] and group["contribution"] == 0
    rules = {n["rule_id"] for n in explanation["chain"]}
    assert {"r03_conflict", "r12_clarify"} <= rules


def test_parent_and_subtype_do_not_receive_duplicate_contributions(app):
    _, explanation = explain(app, {"observations": [observation("dry_cough"), observation("cough")]})
    h = hypothesis(explanation)
    assert next(r for r in h["supporting"] if r["symptom_id"] == "dry_cough")["used_in_score"]
    assert not next(r for r in h["supporting"] if r["symptom_id"] == "cough")["used_in_score"]
    normalized = next(n for n in explanation["chain"] if term_args(n["conclusion"], "sign") == ["cough", "present"])
    assert "Сухой кашель" in normalized["facts"][0]["text"]


@pytest.mark.parametrize("labs,status", [
    ([lab()], "supports"),
    ([lab(value="not_detected")], "argues_against"),
    ([lab(), lab(value="not_detected")], "conflicting"),
    ([lab(workflow="pending", value=None)], "indeterminate"),
    ([lab(specimen="unknown")], "indeterminate"),
    ([lab(quality="unknown")], "indeterminate"),
    ([lab(timing=None)], "indeterminate"),
    ([lab(value="invalid")], "indeterminate"),
])
def test_laboratory_uncertainty_and_exact_input_rows(app, labs, status):
    result, explanation = explain(app, {"labs": labs})
    h = hypothesis(explanation, "covid19")
    assert h["laboratory_status"] == status
    assert h["score"]["value"] is None
    item = next(i for i in h["laboratory"]["items"] if i["test_id"] == "sars_cov2_naat")
    original = next(r for r in result["ranking"] if r["disease"] == "covid19")
    assert h["laboratory"]["raw"] == original["laboratory_evidence"]
    assert len(item["rows"]) == len(labs)
    assert item["sources"][0]["sources"]
    assert "не означает отрицательный" in h["laboratory"]["note"]


def test_numeric_lab_is_shown_without_invented_interpretation(app):
    value = {"test_id": "liver_biochemistry_panel", "analyte_id": "alt", "workflow": "completed",
             "specimen": "blood", "quality": "valid", "timing": "reviewed",
             "value": {"number": 125, "unit": "units_per_litre"}}
    _, explanation = explain(app, {"labs": [value]})
    h = hypothesis(explanation, "hepatitis_a")
    assert h["laboratory_status"] == "indeterminate"
    row = next(i for i in h["laboratory"]["items"] if i["analyte_id"] == "alt")["rows"][0]
    assert row["value"] == {"functor": "numeric", "args": [125, "units_per_litre"]}
    assert "125 Ед/л" in row["text"]
    assert h["score"]["value"] is None


def test_chain_dependencies_point_to_preceding_report_conclusions(app):
    result, explanation = explain(app, {"observations": [observation("fever"), observation("cough")]})
    nodes = {n["id"]: n for n in explanation["chain"]}
    assert [n["raw"] for n in explanation["chain"]] == result["forward"]
    for node in explanation["chain"]:
        assert node["rule_definition"]["id"] == node["rule_id"]
        for dependency in node["dependencies"]:
            parent = nodes[dependency["node_id"]]
            assert parent["order"] < node["order"]
            assert parent["conclusion"] == dependency["conclusion"]
    h = hypothesis(explanation)
    assert any(nodes[ident]["rule_id"] == "r05_candidate" for ident in h["chain_node_ids"])


def test_safety_proofs_restriction_context_and_chronic_uncertainty(app):
    payload = {"observations": [observation("dyspnea")],
               "conditions": [{"condition_id": "asthma", "state": "present"}],
               "context": [{"kind": "history", "id": "serious_beta_lactam_hypersensitivity", "value": "present"}]}
    result, explanation = explain(app, payload)
    safety = explanation["safety"]
    assert safety["priority"] == result["safety"]["priority"] == "emergency_assessment"
    assert safety["treatment_safety"] == "unknown"
    alert = next(w for w in safety["warnings"] if w["code"] == "alert")
    assert "Одышка" in alert["text"] and alert["sources"][0]["sources"]
    restriction = next(w for w in safety["warnings"] if w["code"] == "restriction" and "triggered" in w["raw"]["details"])
    assert "выявлено" in restriction["text"] and restriction["required_context"]["functor"] == "history"
    risk = next(w for w in safety["warnings"] if w["code"] == "risk")
    assert "Бронхиальная астма" in risk["text"]
    assert "уточнить подтип" in risk["text"]
    assert risk["raw"]["details"][2] == "context_unresolved"
    assert "не означает безопасность" in safety["note"]


def test_context_applicability_unknown_is_explained(app):
    _, explanation = explain(app, {"observations": [observation("arthralgia")]})
    h = hypothesis(explanation, "rubella")
    row = next(r for r in h["missing"] if r["symptom_id"] == "arthralgia")
    assert row["applicability"] == "unknown"
    assert "не отрицательное" in row["note"]


def test_source_version_mismatch_does_not_attach_current_sources(app):
    diagnosis = app.extensions["diagnosis_service"]
    result = diagnosis.diagnose({"observations": [observation("cough")]})
    explanation = app.extensions["explanation_service"].explain(result, knowledge_sha256="older-fingerprint")
    assert explanation["source_context"] == "mismatch"
    h = hypothesis(explanation)
    assert not h["score"]["decomposition_available"]
    assert h["supporting"][0]["sources"][0]["assertion_id"]
    assert h["supporting"][0]["sources"][0]["sources"] == []
    assert [n["raw"] for n in explanation["chain"]] == result.to_dict()["forward"]


def test_metadata_failure_keeps_original_proofs_and_no_reinference(app, monkeypatch):
    diagnosis = app.extensions["diagnosis_service"]
    result = diagnosis.diagnose({"observations": [observation("fever")]})
    original = result.to_dict()
    def unavailable(*args):
        raise PrologUnavailableError()
    monkeypatch.setattr(diagnosis.prolog, "knowledge_fingerprint", unavailable)
    explanation = ExplanationService(diagnosis.prolog).explain(result)
    assert explanation["source_context"] == "unavailable"
    assert explanation["hypotheses"]
    assert [n["raw"] for n in explanation["chain"]] == original["forward"]
    assert result.to_dict() == original


def test_saved_explanation_does_not_recompute_or_modify_history(app, monkeypatch):
    client = app.test_client()
    p = client.post('/api/patients', json={"full_name": "Учебный Пациент Объяснение (вымышленный)", "is_synthetic": True}).json
    e = client.post('/api/patients/'+p['id']+'/encounters', json={"observations": [observation("fever")]}).json
    assert client.get('/api/encounters/'+e['id']+'/explanation').status_code == 409
    completed = client.post('/api/encounters/'+e['id']+'/diagnose', json={"revision": 1}).json
    saved = client.get('/api/encounters/'+e['id']+'/result').json
    def forbidden(*args):
        pytest.fail('Explanation must never call diagnose again')
    monkeypatch.setattr(app.extensions['diagnosis_service'], 'diagnose', forbidden)
    response = client.get('/api/encounters/'+e['id']+'/explanation')
    assert response.status_code == 200
    assert response.json['source_context'] == 'matching'
    assert response.json['input_snapshot_available']
    assert client.get('/api/encounters/'+e['id']+'/result').json == saved == completed['diagnosis']
    assert client.get('/api/encounters/'+e['id']).json == completed
    assert client.get('/api/encounters/missing/explanation').status_code == 404
