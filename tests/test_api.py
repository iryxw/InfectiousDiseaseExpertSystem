import json
from concurrent.futures import ThreadPoolExecutor
import subprocess

import pytest

from app import create_app
from config import BASE_DIR
from models.diagnosis import DiagnosisInput, InputValidationError, SymptomObservation
from models.results import DiagnosisResult, LogicalTerm
from services.diagnosis import DiagnosisService
from services.prolog import PrologService, PrologExecutionError, PrologInputError


@pytest.fixture
def app():
    return create_app({"TESTING": True})


@pytest.fixture
def client(app):
    return app.test_client()


def obs(symptom, state="present", severity="unknown", duration=None):
    return {"symptom_id": symptom, "state": state, "severity": severity, "duration_hours": duration}


@pytest.mark.parametrize("route,count", [("diseases", 15), ("symptoms", 40), ("tests", 15)])
def test_catalogs(client, route, count):
    response = client.get("/api/" + route)
    assert response.status_code == 200
    assert len(response.json["items"]) == count
    assert all("id" in item and "name" in item for item in response.json["items"])


def test_cyrillic_catalog_utf8(client):
    response = client.get("/api/diseases")
    assert "Сезонный грипп" in response.get_data(as_text=True)
    assert "\\u0421" not in response.get_data(as_text=True)


def test_empty_diagnosis(client):
    response = client.post("/api/diagnose", json={})
    assert response.status_code == 200
    result = response.json
    assert result["status"] == "insufficient_data"
    assert result["clinical_probability"] is False
    assert result["patient"] is None
    assert len(result["ranking"]) == 15
    assert all(h["score"] is None and h["score_status"] == "undefined" for h in result["ranking"])
    assert result["forward"] == []
    assert result["safety"]["treatment_safety"] == "unknown"


def test_unknown_is_not_absent(client):
    unknown = client.post("/api/diagnose", json={"observations": [obs("fever", "unknown")]}).json
    absent = client.post("/api/diagnose", json={"observations": [obs("fever", "absent")]}).json
    u = next(h for h in unknown["ranking"] if h["disease"] == "influenza")
    a = next(h for h in absent["ranking"] if h["disease"] == "influenza")
    assert u["score"] is None
    assert a["score"] < 0


def test_synthetic_patient_unicode_and_quotes_roundtrip(client):
    patient = {"id": "тест-1", "full_name": "Вымышленный О'Тестов \"Ёж\"", "is_synthetic": True,
               "age_months": 240, "sex": "unknown"}
    response = client.post("/api/diagnose", json={"patient": patient})
    assert response.status_code == 200
    assert response.json["patient"] == patient


def test_typed_input_and_output(app):
    data = DiagnosisInput.from_dict({"observations": [obs("cough", severity="mild", duration=48)],
                                     "context": [{"kind": "age_group", "value": "adult"}],
                                     "asked": [{"kind": "symptom", "id": "fever"}]})
    service = app.extensions["diagnosis_service"]
    result = service.diagnose(data)
    assert isinstance(result, DiagnosisResult)
    assert isinstance(result.ranking[0].components[0], LogicalTerm)
    assert result.forward and isinstance(result.forward[0].proof, LogicalTerm)


def test_dataclass_constructor_does_not_bypass_validation(app):
    data = DiagnosisInput(observations=(SymptomObservation("cough", "invented"),))
    with pytest.raises(InputValidationError):
        app.extensions["diagnosis_service"].diagnose(data)


def test_questions_match_report_and_skip_asked(client):
    data = {"observations": [obs("fever")], "asked": [{"kind": "symptom", "id": "koplik_spots"}]}
    questions = client.post("/api/questions", json=data)
    report = client.post("/api/diagnose", json=data)
    assert questions.status_code == 200
    assert questions.json["items"] == report.json["questions"]
    assert not any(q["id"] == {"functor": "symptom", "args": ["koplik_spots"]} for q in questions.json["items"])


def test_safety_and_known_restriction_preserved(client):
    data = {"observations": [obs("dyspnea", severity="severe", duration=1)],
            "context": [{"kind": "history", "id": "serious_beta_lactam_hypersensitivity", "value": "present"}]}
    result = client.post("/api/diagnose", json=data).json
    assert result["safety"]["priority"] == "emergency_assessment"
    assert result["safety"]["alerts"]
    assert any("triggered" in warning["details"] for warning in result["safety"]["restrictions"])


def test_lab_support_preserved(client):
    lab = {"test_id": "sars_cov2_naat", "analyte_id": "sars_cov_2", "specimen": "respiratory_swab",
           "workflow": "completed", "value": "detected", "quality": "valid", "timing": "reviewed"}
    response = client.post("/api/diagnose", json={"labs": [lab]})
    assert response.status_code == 200
    row = next(h for h in response.json["ranking"] if h["disease"] == "covid19")
    assert row["laboratory"] == "supports"
    assert row["score"] is None


@pytest.mark.parametrize("data", [None, [], "cough", {"query": "halt"}, {"observations": None},
    {"observations": [obs("cough", "invented")]}, {"observations": [obs("cough", duration=-1)]},
    {"observations": [obs("cough", duration={"min": 5, "max": 2})]},
    {"observations": [obs("cough", "absent", "severe")]},
    {"patient": {"is_synthetic": False}}, {"patient": {"is_synthetic": True, "age_months": True}},
    {"labs": [{"test_id": "sars_cov2_naat", "analyte_id": "sars_cov_2", "workflow": "pending", "value": "positive"}]},
    {"context": [{"kind": "execute", "value": "halt"}]}, {"asked": [{"kind": "raw", "id": "halt"}]}])
def test_invalid_arguments(client, data):
    # json=None in Flask's client sends no body: serialize explicitly to exercise JSON null.
    response = client.post("/api/diagnose", data=json.dumps(data), content_type="application/json")
    assert response.status_code == 422
    assert response.json["error"]["code"] == "invalid_input"


@pytest.mark.parametrize("data", [
    {"observations": [obs("invented_symptom")]},
    {"conditions": [{"condition_id": "invented", "state": "present"}]},
    {"labs": [{"test_id": "sars_cov2_naat", "analyte_id": "not_a_target"}]},
    {"context": [{"kind": "stage", "id": "covid19", "value": "pertussis_paroxysmal"}]},
])
def test_semantic_validation_is_prolog_authority(client, data):
    response = client.post("/api/diagnose", json=data)
    assert response.status_code == 422
    assert "api_bridge_request" not in response.get_data(as_text=True)
    assert client.post("/api/diagnose", json={}).status_code == 200


@pytest.mark.parametrize("bad", ["{", '{"observations":[],"observations":[]}', '{"n":NaN}', '{"n":Infinity}'])
def test_malformed_and_ambiguous_json(client, bad):
    assert client.post("/api/diagnose", data=bad, content_type="application/json").status_code == 400


def test_json_http_errors(client, app):
    assert client.post("/api/diagnose", data="{}").status_code == 415
    assert client.get("/api/diagnose").status_code == 405
    assert client.get("/api/missing").json["error"]["code"] == "not_found"
    app.config["MAX_CONTENT_LENGTH"] = 20
    assert client.post("/api/diagnose", data=" " * 30, content_type="application/json").status_code == 413


def test_injection_in_id_is_rejected(client):
    text = "cough),assertz(injected),halt.%"
    response = client.post("/api/diagnose", json={"observations": [obs(text)]})
    assert response.status_code == 422
    assert client.get("/api/diseases").status_code == 200


def test_free_text_never_enters_prolog(app, monkeypatch):
    service = app.extensions["diagnosis_service"]
    original = service.prolog.request
    captured = []

    def capture(operation, case=None):
        captured.append(case)
        return original(operation, case)

    monkeypatch.setattr(service.prolog, "request", capture)
    result = service.diagnose({"patient": {"is_synthetic": True, "full_name": "Вымышленный: '),halt. % \""}})
    assert result.patient.full_name.startswith("Вымышленный")
    assert "patient" not in captured[0]
    assert "halt" not in json.dumps(captured)


def test_encoded_data_cannot_be_executed_even_without_python_validation(app):
    service = app.extensions["diagnosis_service"].prolog
    case = DiagnosisInput.from_dict({}).case_payload()
    case["observations"] = [{"symptom_id": "x),halt.%", "state": "present", "severity": "unknown", "duration_hours": None}]
    with pytest.raises(PrologInputError):
        service.request("diagnose", case)
    assert service.check_connection()


def test_unavailable_runtime_is_json_503(tmp_path):
    app = create_app({"TESTING": True, "KNOWLEDGE_DIR": tmp_path})
    with app.test_client() as client:
        assert client.get("/diagnosis").status_code == 200
        response = client.get("/api/diseases")
        assert response.status_code == 503
        assert str(tmp_path) not in response.get_data(as_text=True)


def test_parallel_requests_are_isolated(app):
    def request_one(i):
        with app.test_client() as client:
            data = {"patient": {"id": f"synthetic-{i}", "full_name": f"Вымышленный {i}", "is_synthetic": True}}
            if i % 2:
                data["observations"] = [obs("dyspnea", severity="severe", duration=1)]
            response = client.post("/api/diagnose", json=data)
            assert response.status_code == 200
            return response.json

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(request_one, range(12)))
    for i, result in enumerate(results):
        assert result["patient"]["id"] == f"synthetic-{i}"
        assert bool(result["safety"]["alerts"]) == bool(i % 2)
        if not i % 2:
            assert result["forward"] == []


def test_repeated_requests_reproducible(client):
    data = {"observations": [obs("fever", severity="mild", duration=24)]}
    assert client.post("/api/diagnose", json=data).json == client.post("/api/diagnose", json=data).json


def test_prolog_exception_does_not_leak_and_worker_recovers(app, monkeypatch):
    service = app.extensions["diagnosis_service"].prolog

    class BrokenEngine:
        def query(self, *args, **kwargs):
            raise RuntimeError("private-patient-secret in raw query")

    with monkeypatch.context() as patch:
        patch.setattr(service, "_get_engine", lambda: BrokenEngine())
        with app.test_client() as client:
            response = client.post("/api/diagnose", json={})
            assert response.status_code == 503
            assert "private-patient-secret" not in response.get_data(as_text=True)
    assert service.check_connection()


def test_worker_native_engine_is_released(app):
    from services.prolog import _worker
    from pyswip.core import PL_thread_self

    app.extensions["diagnosis_service"].catalog("diseases")
    assert _worker.submit(PL_thread_self).result() == -1


def test_full_queue_is_recoverable_json_503(app, monkeypatch):
    import services.prolog as bridge

    class FullQueue:
        def acquire(self, blocking):
            return False

    with monkeypatch.context() as patch:
        patch.setattr(bridge, "_capacity", FullQueue())
        with app.test_client() as client:
            assert client.get("/api/symptoms").status_code == 503
    assert app.extensions["diagnosis_service"].prolog.check_connection()


def test_bad_prolog_protocol_response_is_safe(app, monkeypatch):
    service = app.extensions["diagnosis_service"]
    monkeypatch.setattr(service.prolog, "request", lambda *args: {"unexpected": True})
    with pytest.raises(PrologExecutionError):
        service.diagnose({})


def test_non_finite_model_input_rejected(client):
    response = client.post("/api/diagnose", data='{"observations":[{"symptom_id":"cough","duration_hours":1e999}]}',
                           content_type="application/json")
    assert response.status_code == 422


def test_direct_transport_rejects_non_json_arguments(app):
    service = app.extensions["diagnosis_service"].prolog
    with pytest.raises(PrologInputError):
        service.request("diagnose", {"observations": float("nan")})


def test_input_limits_enforced(client):
    response = client.post("/api/diagnose", json={"observations": [obs("cough")] * 501})
    assert response.status_code == 422


@pytest.mark.parametrize("case,payload", [
    ("case{}", {}),
    ("case{observations:[obs(cough,absent,unknown,unknown)]}", {"observations": [obs("cough", "absent")]}),
    ("case{observations:[obs(dyspnea,present,severe,hours(1))]}", {"observations": [obs("dyspnea", severity="severe", duration=1)]}),
])
def test_api_exactly_matches_direct_prolog(client, case, payload):
    command = ["C:/Tools/swipl/bin/swipl.exe", "-q", "-s", "knowledge/api_bridge.pl", "-g",
               "set_stream(current_output,encoding(utf8)),inference_report(" + case +
               ",R),api_json_value(R,J),atom_json_dict(A,J,[width(0)]),writeln(A)", "-t", "halt"]
    completed = subprocess.run(command, cwd=BASE_DIR, capture_output=True, timeout=30, check=True)
    direct = DiagnosisResult.from_prolog(json.loads(completed.stdout.decode("utf-8"))).to_dict()
    response = client.post("/api/diagnose", json=payload)
    assert response.status_code == 200
    assert response.json == direct
