"""Hybrid coordination, real engine parity, lossy projection and safety invariants."""
from copy import deepcopy
import json
from types import SimpleNamespace

import pytest

from app import create_app
from models.diagnosis import DiagnosisInput, InputValidationError, SymptomObservation
from services.hybrid import HybridDiagnosisService, ProjectionConflict, project_ml
from services.ml import MLService
from services.ml_data import DATA_DIR
from services.prolog import PrologExecutionError, PrologInputError, PrologUnavailableError


@pytest.fixture(scope="module")
def catalog():
    return json.loads((DATA_DIR / "catalog.json").read_text(encoding="utf-8"))


def prolog_result(status="educational_hypotheses_only"):
    return {"status": status, "ranking": [
        {"disease": "influenza", "score": 20, "rank": 1, "data_status": "hypothesis_only_not_diagnosis"},
        {"disease": "covid19", "score": 10, "rank": 2, "data_status": "limited_evidence"},
        {"disease": "varicella", "score": None, "rank": None, "data_status": "insufficient_data"}],
        "safety": {"priority": "emergency_assessment", "alerts": [{"code": "fixture_alert"}],
                   "restrictions": [{"code": "fixture_restriction"}], "treatment_safety": "unknown"},
        "forward": [{"proof": "unchanged fixture"}], "questions": ["unchanged"], "clinical_probability": False}


class Logic:
    def __init__(self, value=None, error=None):
        self.value = value or prolog_result()
        self.error, self.calls = error, 0

    def diagnose(self, request):
        self.calls += 1
        if self.error:
            raise self.error("private input must not leak")
        return SimpleNamespace(to_dict=lambda: deepcopy(self.value))


class ML:
    def __init__(self, catalog, prediction="influenza", error=None, insufficient=False):
        self.catalog, self.prediction, self.error = catalog, prediction, error
        self.insufficient, self.calls, self.input = insufficient, 0, None
        self.metadata = {"selected_model": "random_forest", "dataset_sha256": "049bab771e4465a4db5bac7115f6e49b490e662584008bdc6ce3e95c929b73bc"}

    def classify(self, case):
        self.calls += 1
        self.input = deepcopy(case)
        if self.error:
            raise self.error("private model details must not leak")
        return {"status": "insufficient_data" if self.insufficient else "classified",
                "class_id": None if self.insufficient else self.prediction, "known_features": 2,
                "safety": {"priority": "safe"}, "primary_ranking": [], "clinical_probability": True}


@pytest.mark.parametrize("prediction,status,matched,ml_only", [
    ("influenza", "agreement", ["influenza"], []),
    ("covid19", "overlap_with_different_leader", ["covid19"], []),
    ("varicella", "disagreement", [], ["varicella"]),
])
def test_reconcile_sets_safety_and_no_blending(catalog, prediction, status, matched, ml_only):
    logic = Logic()
    ml = ML(catalog, prediction)
    report = HybridDiagnosisService(logic, lambda: ml).diagnose({})
    assert report["comparison"]["status"] == status
    assert report["comparison"]["matched"] == matched
    assert report["comparison"]["ml_only"] == ml_only
    assert report["comparison"]["prolog_only"] == [x for x in ["influenza", "covid19"] if x != prediction]
    assert report["primary_ranking"] == logic.value["ranking"]
    assert report["safety"] == logic.value["safety"]
    assert report["engines"]["prolog"]["result"] == logic.value
    assert "safety" not in report["engines"]["ml"]["result"]
    assert report["clinical_probability"] is False
    assert logic.calls == ml.calls == 1


def test_ties_and_unranked_laboratory(catalog):
    value = prolog_result()
    value["ranking"][1]["rank"] = 1
    report = HybridDiagnosisService(Logic(value), lambda: ML(catalog, "covid19")).diagnose({})
    assert report["comparison"]["status"] == "agreement"
    assert report["comparison"]["prolog_leaders"] == ["influenza", "covid19"]
    value["ranking"] = [dict(value["ranking"][1], score=None, rank=None)]
    report = HybridDiagnosisService(Logic(value), lambda: ML(catalog, "covid19")).diagnose({})
    assert report["comparison"]["status"] == "agreement"


@pytest.mark.parametrize("error,expected", [(PrologUnavailableError, "unavailable"), (PrologExecutionError, "error"),
                                           (RuntimeError, "error"), (PrologInputError, "invalid_input")])
def test_prolog_failure_does_not_cancel_ml(catalog, error, expected):
    ml = ML(catalog)
    report = HybridDiagnosisService(Logic(error=error), lambda: ml).diagnose({})
    assert ml.calls == 1 and report["engines"]["ml"]["status"] == "ok"
    assert report["engines"]["prolog"]["status"] == expected
    assert report["safety"] is None and report["safety_status"] == "unavailable_not_safe"
    assert report["comparison"]["status"] == "not_comparable"
    assert report["comparison"]["ml_only"] == ["influenza"]
    assert "private" not in json.dumps(report)


@pytest.mark.parametrize("error,expected", [(FileNotFoundError, "unavailable"), (ImportError, "unavailable"),
                                           (ValueError, "error"), (RuntimeError, "error")])
def test_ml_failure_preserves_prolog(catalog, error, expected):
    logic = Logic()
    report = HybridDiagnosisService(logic, lambda: ML(catalog, error=error)).diagnose({})
    assert report["engines"]["ml"]["status"] == expected
    assert report["engines"]["prolog"]["status"] == "ok"
    assert report["status"] == "partial"
    assert report["primary_ranking"] == logic.value["ranking"]
    assert report["safety"] == logic.value["safety"]
    assert "private" not in json.dumps(report)


@pytest.mark.parametrize("prolog_insufficient,ml_insufficient", [(True, False), (False, True), (True, True)])
def test_one_or_both_insufficient(catalog, prolog_insufficient, ml_insufficient):
    value = prolog_result("insufficient_data" if prolog_insufficient else "educational_hypotheses_only")
    report = HybridDiagnosisService(Logic(value), lambda: ML(catalog, insufficient=ml_insufficient)).diagnose({})
    assert report["comparison"]["status"] == "not_comparable"
    assert report["status"] == ("insufficient_data" if prolog_insufficient and ml_insufficient else "partial")
    assert "safety" not in (report["engines"]["ml"]["result"] or {})
    assert "clinical_probability" not in (report["engines"]["ml"]["result"] or {})


def test_both_fail_and_unknown_class(catalog):
    report = HybridDiagnosisService(Logic(error=RuntimeError), lambda: ML(catalog, error=RuntimeError)).diagnose({})
    assert report["status"] == "unavailable"
    report = HybridDiagnosisService(Logic(), lambda: ML(catalog, "not_a_known_disease")).diagnose({})
    assert report["engines"]["ml"]["status"] == "unknown_class"
    assert not report["comparison"]["ml_only"]
    assert report["status"] == "partial"


def test_missing_catalog_and_metrics_do_not_cancel_prolog(catalog, tmp_path):
    report = HybridDiagnosisService(Logic(), lambda: ML(catalog), catalog_path=tmp_path / "absent.json").diagnose({})
    assert report["engines"]["ml"]["status"] == "unavailable" and report["safety"]
    report = HybridDiagnosisService(Logic(), lambda: ML(catalog), report_path=tmp_path / "absent.json").diagnose({})
    assert report["engines"]["ml"]["status"] == "ok"
    assert report["engines"]["ml"]["quality"]["status"] == "unavailable"


def test_projection_metadata_intervals_and_unknowns(catalog):
    request = DiagnosisInput.from_dict({"patient": {"full_name": "Вымышленный Тест", "is_synthetic": True},
        "observations": [{"symptom_id": "cough", "state": "present", "severity": "moderate", "duration_hours": {"min": 24, "max": 48}},
                         {"symptom_id": "fever", "state": "unknown"}],
        "context": [{"kind": "age_group", "value": "adult"}]})
    case, notes = project_ml(request, catalog)
    assert case["symptoms"]["cough"] == {"state": "present", "severity": "moderate", "duration_hours": None}
    assert case["symptoms"]["fever"]["state"] == "unknown"
    assert "full_name" not in json.dumps(case) and "patient" not in case
    assert any(n["code"] == "interval_duration_omitted" for n in notes)
    assert "headache" not in case["symptoms"]


def test_conflicting_symptom_prolog_still_returns(catalog):
    data = {"observations": [{"symptom_id": "cough", "state": "present"}, {"symptom_id": "cough", "state": "absent"}]}
    logic = Logic()
    model = ML(catalog)
    report = HybridDiagnosisService(logic, lambda: model).diagnose(data)
    assert report["engines"]["ml"]["status"] == "input_unrepresentable"
    assert model.calls == 0 and logic.calls == 1
    assert report["safety"] == logic.value["safety"]


def test_duplicate_metadata_omissions_and_exact_points(catalog):
    data = {"observations": [{"symptom_id": "cough", "state": "present", "severity": "mild", "duration_hours": 24},
                             {"symptom_id": "cough", "state": "present", "severity": "severe", "duration_hours": 48},
                             {"symptom_id": "fever", "state": "present", "duration_hours": {"min": 4, "max": 4}},
                             {"symptom_id": "rash", "state": "present", "duration_hours": 9000}]}
    case, notes = project_ml(DiagnosisInput.from_dict(data), catalog)
    assert case["symptoms"]["cough"]["duration_hours"] is None
    assert case["symptoms"]["cough"]["severity"] == "unknown"
    assert case["symptoms"]["fever"]["duration_hours"] == 4
    assert {n["code"] for n in notes} >= {"conflicting_duration_omitted", "conflicting_severity_omitted"}


def lab(value="detected", **kwargs):
    return {"test_id": "sars_cov2_naat", "analyte_id": "sars_cov_2", "workflow": "completed",
            "specimen": "respiratory_swab", "value": value, "quality": "valid", "timing": "reviewed", **kwargs}


def test_lab_projection_and_conflict(catalog):
    case, _ = project_ml(DiagnosisInput.from_dict({"labs": [lab()]}), catalog)
    assert case["labs"]["sars_cov2_naat:sars_cov_2"] == "positive"
    case, notes = project_ml(DiagnosisInput.from_dict({"labs": [lab(quality="unknown")]}), catalog)
    assert not case["labs"] and notes
    with pytest.raises(ProjectionConflict):
        project_ml(DiagnosisInput.from_dict({"labs": [lab(), lab("not_detected")]}), catalog)
    with pytest.raises(ProjectionConflict):
        project_ml(DiagnosisInput.from_dict({"conditions": [{"condition_id": "asthma", "state": "present"},
                                                             {"condition_id": "asthma", "state": "absent"}]}), catalog)


@pytest.mark.parametrize("data", [[], {"override_safety": True},
    {"observations": [{"symptom_id": "cough", "state": "invented"}]},
    {"patient": {"is_synthetic": False}}, DiagnosisInput(observations=(SymptomObservation("cough", "bad"),))])
def test_shared_structural_validation_before_execution(catalog, data):
    logic = Logic()
    with pytest.raises(InputValidationError):
        HybridDiagnosisService(logic, lambda: ML(catalog)).diagnose(data)
    assert logic.calls == 0


def test_real_api_engines_match_and_model_quality():
    app = create_app({"TESTING": True, "DATABASE": ":memory:"})
    client = app.test_client()
    data = {"observations": [{"symptom_id": "dyspnea", "state": "present", "severity": "severe"}],
            "context": [{"kind": "history", "id": "serious_beta_lactam_hypersensitivity", "value": "present"}]}
    before = deepcopy(data)
    direct = client.post("/api/diagnose", json=data).json
    response = client.post("/api/hybrid/diagnose", json=data)
    assert response.status_code == 200
    report = response.json
    assert report["engines"]["prolog"]["result"] == direct
    assert report["safety"] == direct["safety"] and report["safety"]["priority"] == "emergency_assessment"
    assert report["primary_ranking"] == direct["ranking"]
    model = MLService.load()
    case, _ = project_ml(DiagnosisInput.from_dict(data), model.catalog)
    assert report["engines"]["ml"]["result"]["class_id"] == model.classify(case)["class_id"]
    assert report["engines"]["ml"]["quality"]["test_accuracy"] == pytest.approx(.1833333333333)
    assert data == before
    assert client.post("/api/hybrid/diagnose", json={}).json["status"] == "insufficient_data"
    assert client.post("/api/hybrid/diagnose", json={"observations": [{"symptom_id": "not_in_catalog"}]}).status_code == 422
    assert client.post("/api/hybrid/diagnose", data='{"a":1,"a":2}', content_type="application/json").status_code == 400
    assert client.post("/api/hybrid/diagnose", data="{}", content_type="text/plain").status_code == 415
    assert client.get("/hybrid").status_code == 200


def test_saved_encounter_reassessment_is_read_only(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": tmp_path / "history.sqlite3"})
    client = app.test_client()
    patient = client.post("/api/patients", json={"full_name": "Вымышленный Гибрид Тест", "is_synthetic": True}).json
    draft = client.post("/api/patients/" + patient["id"] + "/encounters", json={}).json
    assert client.get("/api/encounters/" + draft["id"] + "/hybrid").status_code == 409
    done = client.post("/api/encounters/" + draft["id"] + "/diagnose", json={"revision": draft["revision"]})
    assert done.status_code == 200
    before = client.get("/api/encounters/" + draft["id"] + "/result").json
    response = client.get("/api/encounters/" + draft["id"] + "/hybrid")
    assert response.status_code == 200
    assert response.json["context"]["mode"] == "current_reassessment_of_saved_input"
    assert response.json["context"]["saved_result_unchanged"] is True
    assert response.json["context"]["input_snapshot"] == before["input_snapshot"]
    assert client.get("/api/encounters/" + draft["id"] + "/result").json == before
    assert client.get("/api/encounters/not-found/hybrid").status_code == 404


def test_api_partial_and_total_failure(catalog):
    app = create_app({"TESTING": True, "DATABASE": ":memory:"})
    app.extensions["hybrid_service"] = HybridDiagnosisService(Logic(error=RuntimeError), lambda: ML(catalog))
    client = app.test_client()
    response = client.post("/api/hybrid/diagnose", json={})
    assert response.status_code == 200 and response.json["status"] == "partial"
    app.extensions["hybrid_service"] = HybridDiagnosisService(Logic(error=RuntimeError), lambda: ML(catalog, error=RuntimeError))
    response = client.post("/api/hybrid/diagnose", json={})
    assert response.status_code == 503 and response.json["safety"] is None


def test_comparison_artifact_uses_full_test_and_preserves_invariants():
    report = json.loads((DATA_DIR.parents[1] / "docs/hybrid-stage13-results/comparison.json").read_text(encoding="utf-8"))
    stage12 = json.loads((DATA_DIR / "artifacts/report.json").read_text(encoding="utf-8"))
    assert report["count"] == report["safety_preserved"] == report["primary_preserved"] == 300
    assert {row["sample_id"] for row in report["cases"]} == set(stage12["split"]["test"]["sample_ids"])
    assert report["metrics"]["prolog"] == report["metrics"]["hybrid_primary"]
    assert report["metrics"]["ml"] == stage12["comparison"]["random_forest"]["test"]
    assert report["model_unchanged"] is True
