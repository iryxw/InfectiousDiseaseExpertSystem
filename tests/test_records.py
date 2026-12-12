import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from app import create_app
from database import ensure_schema, get_db, transaction
from database.repository import Repository
from services.records import seed_demo
from services.prolog import PrologExecutionError


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": tmp_path / "records.sqlite3"})


@pytest.fixture
def client(app):
    return app.test_client()


def patient(client, **extra):
    value = {"full_name": "Учебный Пациент (вымышленный)", "is_synthetic": True,
             "conditions": [{"condition_id": "asthma", "state": "present"}]}
    value.update(extra)
    response = client.post("/api/patients", json=value)
    assert response.status_code == 201, response.json
    return response.json


def encounter(client, patient_id, **extra):
    response = client.post(f"/api/patients/{patient_id}/encounters", json=extra)
    assert response.status_code == 201, response.json
    return response.json


def completed(client):
    p = patient(client)
    e = encounter(client, p["id"], observations=[{"symptom_id": "dyspnea", "state": "present", "severity": "severe", "duration_hours": 1}],
                  labs=[{"test_id": "sars_cov2_naat", "analyte_id": "sars_cov_2", "specimen": "respiratory_swab",
                         "workflow": "completed", "value": "detected", "quality": "valid", "timing": "reviewed"}])
    response = client.post(f"/api/encounters/{e['id']}/diagnose", json={"revision": 1})
    assert response.status_code == 200, response.json
    return p, response.json


def test_schema_lazy_and_idempotent(app):
    with app.app_context():
        db = get_db()
        assert db.execute("PRAGMA user_version").fetchone()[0] == 0
        ensure_schema()
        ensure_schema()
        assert db.execute("PRAGMA user_version").fetchone()[0] == 1
        names = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert names == {"patients", "patient_conditions", "encounters", "symptom_observations", "lab_results", "diagnosis_results"}
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_unversioned_nonempty_database_not_overwritten(app):
    with app.app_context():
        db = get_db()
        db.execute("CREATE TABLE user_work(value TEXT)")
        db.execute("INSERT INTO user_work VALUES ('keep')")
        db.commit()
        with pytest.raises(sqlite3.DatabaseError):
            ensure_schema()
        assert db.execute("SELECT value FROM user_work").fetchone()[0] == "keep"


def test_foreign_keys_and_synthetic_check(app):
    with app.app_context():
        db = ensure_schema()
        with pytest.raises(sqlite3.IntegrityError), transaction(db, write=True):
            db.execute("INSERT INTO patient_conditions VALUES ('missing','asthma','present')")
        with pytest.raises(sqlite3.IntegrityError), transaction(db, write=True):
            db.execute("""INSERT INTO patients VALUES ('p','Synthetic',24,'unknown',0,'not_collected',1,'now','now')""")


def test_patient_crud_and_revision(client):
    p = patient(client)
    assert p["revision"] == 1
    assert p["conditions_completeness"] == "not_collected"
    assert client.get(f"/api/patients/{p['id']}").json == p
    patch = {"revision": 1, "full_name": "Другая Учебная Карточка", "conditions": [], "conditions_completeness": "explicitly_reviewed"}
    response = client.patch(f"/api/patients/{p['id']}", json=patch)
    assert response.status_code == 200
    assert response.json["revision"] == 2
    assert response.json["conditions"] == []
    assert client.patch(f"/api/patients/{p['id']}", json=patch).status_code == 409
    assert client.delete(f"/api/patients/{p['id']}?revision=1").status_code == 409
    assert client.delete(f"/api/patients/{p['id']}?revision=2").status_code == 204
    assert client.get(f"/api/patients/{p['id']}").status_code == 404


def test_russian_search_and_literal_sql_tokens(client):
    p = patient(client, full_name="Вымышленная Ёлкина Тестовая")
    response = client.get("/api/patients", query_string={"q": "ёлКИНА"})
    assert [r["id"] for r in response.json["items"]] == [p["id"]]
    assert client.get("/api/patients", query_string={"q": "' OR 1=1 --"}).json["total"] == 0
    assert client.get("/api/patients", query_string={"q": "%"}).json["total"] == 0
    assert client.get("/api/patients", query_string={"q": p["id"]}).json["total"] == 1


def test_pagination(client):
    patient(client)
    patient(client)
    result = client.get("/api/patients?limit=1&offset=1").json
    assert result["total"] == 2 and len(result["items"]) == 1


@pytest.mark.parametrize("data", [None, {}, {"full_name": " ", "is_synthetic": True},
    {"full_name": "Учебный", "is_synthetic": False}, {"full_name": "Учебный", "is_synthetic": True, "age_months": -1},
    {"full_name": "Учебный", "is_synthetic": True, "conditions": [{"condition_id": "asthma"}, {"condition_id": "asthma"}]},
    {"full_name": "Учебный", "is_synthetic": True, "conditions": [{"condition_id": "invented"}]},
    {"full_name": "Учебный", "is_synthetic": True, "unexpected": 1}])
def test_patient_validation(client, data):
    response = client.post("/api/patients", data=json.dumps(data), content_type="application/json")
    assert response.status_code == 422


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1", "limit=1&limit=2", "x=1", "q=a&q=b"])
def test_invalid_list_query(client, query):
    assert client.get("/api/patients?" + query).status_code == 422


def test_conditions_catalog(client):
    response = client.get("/api/conditions")
    assert response.status_code == 200 and len(response.json["items"]) == 10


def test_encounter_save_patch_complete(client):
    p = patient(client)
    e = encounter(client, p["id"], observed_at="2026-12-10T12:00:00+03:00",
                  observations=[{"symptom_id": "cough", "state": "unknown"}])
    assert e["observed_at"].startswith("2026-12-10T09:00:00")
    assert e["observations"][0]["state"] == "unknown"
    patch = {"revision": 1, "observations": [{"symptom_id": "cough", "state": "absent"}]}
    updated = client.patch(f"/api/encounters/{e['id']}", json=patch)
    assert updated.status_code == 200 and updated.json["revision"] == 2
    assert client.patch(f"/api/encounters/{e['id']}", json=patch).status_code == 409
    finished = client.post(f"/api/encounters/{e['id']}/diagnose", json={"revision": 2})
    assert finished.status_code == 200
    data = finished.json
    assert data["status"] == "completed" and data["revision"] == 3
    assert data["diagnosis"]["result"]["status"] == "insufficient_data"
    assert len(data["diagnosis"]["knowledge_sha256"]) == 64
    assert data["diagnosis"]["input_snapshot"]["observations"][0]["state"] == "absent"
    assert client.patch(f"/api/encounters/{e['id']}", json={"revision": 3, "observations": []}).status_code == 409
    assert client.post(f"/api/encounters/{e['id']}/diagnose", json={"revision": 3}).status_code == 409


def test_patient_and_anamnesis_snapshot_frozen_at_encounter_creation(client):
    p = patient(client, age_months=240)
    e = encounter(client, p["id"])
    patch = {"revision": 1, "full_name": "Изменённая Учебная Карточка", "age_months": 241, "conditions": []}
    assert client.patch(f"/api/patients/{p['id']}", json=patch).status_code == 200
    result = client.post(f"/api/encounters/{e['id']}/diagnose", json={"revision": 1}).json
    assert result["patient_snapshot"]["full_name"] == p["full_name"]
    saved = result["diagnosis"]["input_snapshot"]
    assert saved["patient"]["age_months"] == 240
    assert saved["conditions"] == p["conditions"]


def test_history_is_independent_of_current_prolog_and_patient(client, app, monkeypatch):
    p, e = completed(client)
    snapshot = e["diagnosis"]
    assert snapshot["result"]["safety"]["priority"] == "emergency_assessment"
    assert any(h["laboratory"] == "supports" for h in snapshot["result"]["ranking"])

    def forbidden(*args, **kwargs):
        raise AssertionError("History must not call Prolog")

    monkeypatch.setattr(app.extensions["diagnosis_service"], "diagnose", forbidden)
    monkeypatch.setattr(app.extensions["diagnosis_service"].prolog, "request", forbidden)
    assert client.delete(f"/api/patients/{p['id']}?revision=1").status_code == 204
    saved = client.get(f"/api/encounters/{e['id']}").json
    assert saved["patient_id"] is None
    assert saved["diagnosis"] == snapshot
    assert client.get(f"/api/encounters/{e['id']}/result").json == snapshot
    assert client.get("/api/encounters").json["total"] == 1


def test_deletion_removes_drafts_and_current_conditions(client, app):
    p = patient(client)
    e = encounter(client, p["id"])
    assert client.delete(f"/api/patients/{p['id']}?revision=1").status_code == 204
    assert client.get(f"/api/encounters/{e['id']}").status_code == 404
    with app.app_context():
        assert get_db().execute("SELECT count(*) FROM patient_conditions").fetchone()[0] == 0


def test_completion_error_preserves_draft(client, app, monkeypatch):
    p = patient(client)
    e = encounter(client, p["id"])

    def fail(*args):
        raise PrologExecutionError("Failure fixture")

    monkeypatch.setattr(app.extensions["diagnosis_service"], "diagnose", fail)
    assert client.post(f"/api/encounters/{e['id']}/diagnose", json={"revision": 1}).status_code == 503
    saved = client.get(f"/api/encounters/{e['id']}").json
    assert saved["status"] == "draft" and saved["diagnosis"] is None


def test_completion_write_failure_rolls_back_full_transaction(client, app, monkeypatch):
    p = patient(client)
    e = encounter(client, p["id"])
    original = Repository.complete

    def fail_after_writes(self, *args):
        original(self, *args)
        raise sqlite3.IntegrityError("rollback fixture")

    monkeypatch.setattr(Repository, "complete", fail_after_writes)
    assert client.post(f"/api/encounters/{e['id']}/diagnose", json={"revision": 1}).status_code == 409
    saved = client.get(f"/api/encounters/{e['id']}").json
    assert saved["revision"] == 1 and saved["status"] == "draft" and saved["diagnosis"] is None


def test_patient_update_failure_rolls_back_current_anamnesis(client, monkeypatch):
    p = patient(client)
    original = Repository.replace_conditions

    def fail(self, *args):
        original(self, *args)
        raise sqlite3.IntegrityError("rollback fixture")

    monkeypatch.setattr(Repository, "replace_conditions", fail)
    assert client.patch(f"/api/patients/{p['id']}", json={"revision": 1, "full_name": "Changed", "conditions": []}).status_code == 409
    assert client.get(f"/api/patients/{p['id']}").json == p


def test_no_write_transaction_held_during_inference(client, app, monkeypatch):
    p = patient(client)
    e = encounter(client, p["id"])
    service = app.extensions["diagnosis_service"]
    original = service.diagnose

    def checked(data):
        assert not get_db().in_transaction
        return original(data)

    monkeypatch.setattr(service, "diagnose", checked)
    assert client.post(f"/api/encounters/{e['id']}/diagnose", json={"revision": 1}).status_code == 200


def test_saved_result_exactly_matches_stateless_api(client):
    _, e = completed(client)
    saved = e["diagnosis"]
    response = client.post("/api/diagnose", json=saved["input_snapshot"])
    assert response.status_code == 200
    assert response.json == saved["result"]


def test_history_survives_new_application_instance(client, app):
    _, e = completed(client)
    restarted = create_app({"TESTING": True, "DATABASE": app.config["DATABASE"],
                            "KNOWLEDGE_DIR": app.config["DATABASE"].parent / "removed_knowledge"})
    with restarted.test_client() as c:
        assert c.get(f"/api/encounters/{e['id']}/result").json == e["diagnosis"]
        assert c.post("/api/diagnose", json={}).status_code == 503


def test_parallel_first_use_and_patient_creation(app):
    def create_one(i):
        with app.test_client() as c:
            response = c.post("/api/patients", json={"full_name": f"Synthetic concurrent {i}", "is_synthetic": True})
            assert response.status_code == 201
            return response.json["id"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        ids = list(pool.map(create_one, range(8)))
    assert len(set(ids)) == 8
    with app.test_client() as c:
        assert c.get("/api/patients").json["total"] == 8


def test_parallel_patient_update_uses_revision(client, app):
    p = patient(client)

    def update_one(i):
        with app.test_client() as c:
            return c.patch(f"/api/patients/{p['id']}", json={"revision": 1, "full_name": f"Synthetic update {i}"}).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(update_one, range(2))) == [200, 409]


def test_patient_literal_quotes_cannot_modify_schema(client):
    name = "Вымышленный О'Тестов; DROP TABLE patients; --"
    p = patient(client, full_name=name)
    assert client.get(f"/api/patients/{p['id']}").json["full_name"] == name
    assert client.get("/api/patients").json["total"] == 1


def test_concurrent_completion_only_one_result(client, app, monkeypatch):
    p = patient(client)
    e = encounter(client, p["id"])
    barrier = Barrier(2)
    service = app.extensions["diagnosis_service"]
    original = service.diagnose

    def synchronized(data):
        barrier.wait(timeout=15)
        return original(data)

    monkeypatch.setattr(service, "diagnose", synchronized)

    def complete_one(_):
        with app.test_client() as c:
            return c.post(f"/api/encounters/{e['id']}/diagnose", json={"revision": 1}).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(complete_one, range(2))) == [200, 409]
    with app.app_context():
        assert get_db().execute("SELECT count(*) FROM diagnosis_results").fetchone()[0] == 1


@pytest.mark.parametrize("statement", [
    "UPDATE encounters SET observed_at='changed' WHERE id=?",
    "UPDATE encounters SET patient_snapshot_json='{}' WHERE id=?",
    "DELETE FROM encounters WHERE id=?",
    "UPDATE symptom_observations SET state='absent' WHERE encounter_id=?",
    "DELETE FROM symptom_observations WHERE encounter_id=?",
    "INSERT INTO symptom_observations VALUES (?,99,'cough','present','unknown','null')",
    "UPDATE lab_results SET value_json='null' WHERE encounter_id=?",
    "DELETE FROM lab_results WHERE encounter_id=?",
    "INSERT INTO lab_results VALUES (?,99,'sars_cov2_naat','sars_cov_2','unknown','pending','null','unknown','null')",
    "UPDATE diagnosis_results SET result_json='{}' WHERE encounter_id=?",
    "DELETE FROM diagnosis_results WHERE encounter_id=?",
])
def test_completed_data_immutable_at_sql_level(client, app, statement):
    _, e = completed(client)
    with app.app_context():
        db = get_db()
        with pytest.raises(sqlite3.IntegrityError), transaction(db, write=True):
            db.execute(statement, (e["id"],))
    assert client.get(f"/api/encounters/{e['id']}").json["diagnosis"] == e["diagnosis"]


@pytest.mark.parametrize("value", [{"observations": [{"symptom_id": "invented"}]},
    {"observed_at": "2026-12-10T10:00:00"}, {"observed_at": "not a date"},
    {"conditions": []}, {"status": "completed"}, {"observations": None}])
def test_encounter_validation(client, value):
    p = patient(client)
    assert client.post(f"/api/patients/{p['id']}/encounters", json=value).status_code == 422
    assert client.get(f"/api/patients/{p['id']}/encounters").json["total"] == 0


def test_sql_cannot_complete_without_result(client, app):
    p = patient(client)
    e = encounter(client, p["id"])
    with app.app_context():
        db = get_db()
        with pytest.raises(sqlite3.IntegrityError), transaction(db, write=True):
            db.execute("UPDATE encounters SET status='completed',completed_at='now' WHERE id=?", (e["id"],))


def test_patient_history_and_draft_result_conflict(client):
    p = patient(client)
    e = encounter(client, p["id"])
    assert client.get(f"/api/patients/{p['id']}/encounters").json["items"][0]["id"] == e["id"]
    assert client.get(f"/api/encounters/{e['id']}/result").status_code == 409
    assert client.delete(f"/api/patients/{p['id']}").status_code == 422
    assert client.get("/api/patients/does_not_exist").status_code == 404


def test_seed_demo_is_idempotent_and_does_not_invent_results(app):
    with app.app_context():
        service = app.extensions["record_service"]
        assert seed_demo(service) == 3
        assert seed_demo(service) == 0
        assert service.list_patients()["total"] == 3
        assert service.history()["total"] == 0


def test_init_and_seed_cli(app):
    runner = app.test_cli_runner()
    assert runner.invoke(args=["init-db"]).exit_code == 0
    seeded = runner.invoke(args=["seed-demo"])
    assert seeded.exit_code == 0 and "3" in seeded.output
    assert runner.invoke(args=["check-db"]).exit_code == 0
