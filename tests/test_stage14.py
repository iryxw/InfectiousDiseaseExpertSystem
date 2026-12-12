"""Final audit regressions: storage faults, host boundaries, injection and concurrency."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import sqlite3

import pytest

from app import create_app
from database import ensure_schema, get_db


def test_audit_reads_utf8_bom_lockfile(tmp_path):
    from stage14_checks import lock_versions
    path = tmp_path / "requirements.txt"
    path.write_text("blinker==1.9.0\n# comment\nFlask==3.1.3\n", encoding="utf-8-sig")
    assert lock_versions(path) == {"blinker": "1.9.0", "Flask": "3.1.3"}


def test_evaluation_placeholder_refers_to_existing_results():
    response = create_app({"TESTING": True, "DATABASE": ":memory:"}).test_client().get("/evaluation")
    text = response.get_data(as_text=True)
    assert response.status_code == 200 and "В разработке" in text
    assert "РАЗДЕЛ 10 / 10" in text
    assert 'href="/ml"' in text and 'href="/hybrid"' in text
    assert "показатели качества пока не формируются" not in text
    assert "Показатели отсутствуют" not in text


@pytest.mark.parametrize("mode", ["parent_is_file", "database_is_directory", "corrupt", "unknown_version"])
def test_storage_faults_are_safe_503(tmp_path, mode):
    db = tmp_path / "database.sqlite3"
    if mode == "parent_is_file":
        parent = tmp_path / "file"
        parent.write_bytes(b"synthetic fixture")
        db = parent / "data.sqlite3"
    elif mode == "database_is_directory":
        db.mkdir()
    elif mode == "corrupt":
        db.write_bytes(b"synthetic invalid sqlite header")
    else:
        with sqlite3.connect(db) as connection:
            connection.execute("PRAGMA user_version=999")
    before = db.read_bytes() if db.is_file() else None
    app = create_app({"TESTING": True, "DATABASE": db})
    client = app.test_client()
    response = client.get("/api/patients")
    assert response.status_code == 503
    assert response.json["error"]["code"] == "storage_unavailable"
    assert str(tmp_path) not in response.get_data(as_text=True)
    assert client.get("/patients").status_code == 200
    assert client.post("/api/diagnose", json={}).status_code == 200
    if before is not None:
        assert db.read_bytes() == before


def test_missing_database_is_initialized_and_integrity_preserved(tmp_path):
    db = tmp_path / "nested" / "new.sqlite3"
    app = create_app({"TESTING": True, "DATABASE": db})
    assert not db.exists()
    response = app.test_client().get("/api/patients")
    assert response.status_code == 200 and response.json["total"] == 0
    with app.app_context():
        assert get_db().execute("PRAGMA integrity_check").fetchall()[0][0] == "ok"
        assert get_db().execute("PRAGMA foreign_key_check").fetchall() == []


@pytest.mark.parametrize("host", ["untrusted.invalid", "127.0.0.1.attacker.invalid", "localhost.attacker.invalid"])
def test_untrusted_host_is_rejected(host):
    client = create_app({"TESTING": True, "DATABASE": ":memory:"}).test_client()
    assert client.get("/api/patients", headers={"Host": host}).status_code == 400
    assert client.post("/api/hybrid/diagnose", headers={"Host": host}, json={}).status_code == 400


@pytest.mark.parametrize("host,status", [("localhost", 200), ("127.0.0.1:5000", 200), ("[::1]:5000", 400)])
def test_local_host_policy(host, status):
    client = create_app({"TESTING": True, "DATABASE": ":memory:"}).test_client()
    assert client.get("/patients", headers={"Host": host}).status_code == status


@pytest.mark.parametrize("damage", ["missing_fields", "comparison_wrong_type", "null_report", "wrong_catalog"])
def test_invalid_ml_report_is_safe_503(monkeypatch, tmp_path, damage):
    import web
    original = json.loads((web.ROOT / "data/ml/artifacts/report.json").read_text(encoding="utf-8"))
    manifest = json.loads((web.ROOT / "data/ml/manifest.json").read_text(encoding="utf-8"))
    report = deepcopy(original)
    if damage == "missing_fields":
        report = {key: report[key] for key in ("dataset_sha256", "knowledge_sha256")}
    elif damage == "comparison_wrong_type":
        report["comparison"] = []
    elif damage == "wrong_catalog":
        report["catalog"] = None
    else:
        report = None
    folder = tmp_path / "data/ml/artifacts"
    folder.mkdir(parents=True)
    (folder / "report.json").write_text(json.dumps(report), encoding="utf-8")
    (folder.parent / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(web, "ROOT", tmp_path)
    response = create_app({"TESTING": True, "DATABASE": ":memory:"}).test_client().get("/ml")
    assert response.status_code == 503
    assert "Результаты обучения недоступны" in response.get_data(as_text=True)


@pytest.mark.parametrize("path", ["/AGENTS.md", "/Kursovoy_otchet.docx", "/instance/application.sqlite3",
    "/data/ml/artifacts/model.joblib", "/static/../AGENTS.md", "/static/%2e%2e/AGENTS.md",
    "/static/C:/Windows/win.ini", "/api/knowledge/../../AGENTS.md"])
def test_local_files_are_not_exposed(path):
    client = create_app({"TESTING": True, "DATABASE": ":memory:"}).test_client()
    assert client.get(path).status_code == 404


def test_download_parameters_cannot_choose_arbitrary_file():
    client = create_app({"TESTING": True, "DATABASE": ":memory:"}).test_client()
    response = client.get("/ontology/download?path=../../AGENTS.md")
    assert response.status_code == 200 and b"owl:Ontology" in response.data
    response = client.get("/api/knowledge?file=../../AGENTS.md")
    assert response.status_code == 200
    assert {row["name"] for row in response.json["files"]} == {"facts.pl", "rules.pl", "frames.pl", "inference.pl", "inference_context.pl"}


def test_sql_and_prolog_injections_do_not_execute(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": tmp_path / "safe.sqlite3"})
    client = app.test_client()
    name = "Синтетический '); DROP TABLE patients; -- <script>alert(1)</script>"
    patient = client.post("/api/patients", json={"full_name": name, "is_synthetic": True})
    assert patient.status_code == 201
    assert client.get("/api/patients", query_string={"q": "' OR 1=1 --"}).json["total"] == 0
    assert client.get("/api/patients/' OR 1=1 --").status_code == 404
    for symbol in ["cough),halt.", "X),shell('echo injected').", "../facts.pl"]:
        assert client.post("/api/diagnose", json={"observations": [{"symptom_id": symbol}]}).status_code == 422
        assert client.post("/api/hybrid/diagnose", json={"observations": [{"symptom_id": symbol}]}).status_code == 422
    assert client.post("/api/diagnose", json={}).status_code == 200
    with app.app_context():
        db = ensure_schema()
        assert db.execute("SELECT count(*) FROM patients").fetchone()[0] == 1
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not db.execute("PRAGMA foreign_key_check").fetchall()


def test_concurrent_hybrid_requests_are_independent():
    app = create_app({"TESTING": True, "DATABASE": ":memory:"})
    inputs = [{"observations": [{"symptom_id": symptom, "state": "present", "severity": severity}]}
              for symptom, severity in [("cough", "mild"), ("dyspnea", "severe"), ("fever", "moderate"), ("rash", "mild")]]
    with app.test_client() as client:
        expected = [client.post("/api/hybrid/diagnose", json=value).json for value in inputs]

    def request(index):
        with app.test_client() as client:
            response = client.post("/api/hybrid/diagnose", json=inputs[index % 4])
            assert response.status_code == 200
            return index, response.json
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(request, range(12)))
    for index, result in results:
        assert result == expected[index % 4]
