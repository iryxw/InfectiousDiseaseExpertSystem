import sqlite3

import pytest

from app import create_app
from database import get_db
from services.prolog import PrologService, PrologUnavailableError
from web import SECTIONS


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": tmp_path / "local" / "test.sqlite3"})


def test_factory_isolated_config(app):
    other = create_app({"TESTING": True, "DATABASE": ":memory:"})
    assert app.config["DATABASE"] != other.config["DATABASE"]
    assert not app.debug


def test_root_redirect(app):
    response = app.test_client().get("/")
    assert response.status_code == 302
    assert response.headers["Location"] == "/diagnosis"


@pytest.mark.parametrize("section", SECTIONS, ids=[item[0] for item in SECTIONS])
def test_sections(app, section):
    response = app.test_client().get(section[1])
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert f"<h1>{section[2]}</h1>" in html
    assert 'lang="ru"' in html
    assert html.count('aria-current="page"') == 1
    for item in SECTIONS:
        assert f'href="{item[1]}"' in html
    assert "Не для клинического применения" in html
    if section[0] in {"patients", "diagnosis", "history", "diseases", "knowledge"}:
        assert 'id="app"' in html
        assert 'js/ui.js' in html
    elif section[0] == "network":
        assert 'id="network-app"' in html
        assert 'js/network.js' in html
    elif section[0] == "ontology":
        assert 'id="ontology-app"' in html
        assert 'ontology/download' in html
    elif section[0] == "ml":
        assert 'id="ml-app"' in html
        assert "синтетическ" in html.lower()
    elif section[0] == "hybrid":
        assert 'id="hybrid-app"' in html
        assert 'js/hybrid.js' in html
    else:
        assert "В разработке" in html


def test_invalid_requests(app):
    client = app.test_client()
    assert client.get("/missing").status_code == 404
    assert client.post("/diagnosis", data={"query": "halt"}).status_code == 405


def test_stylesheet(app):
    assert app.test_client().get("/static/css/style.css").status_code == 200


def test_sqlite_lifecycle(app):
    with app.app_context():
        connection = get_db()
        assert connection is get_db()
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert connection.execute("SELECT 1 AS value").fetchone()["value"] == 1
        assert connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall() == []
        connection.execute("CREATE TABLE environment_check (value TEXT)")
        connection.execute("INSERT INTO environment_check VALUES (?)", ("учебный тест",))
        connection.commit()
    with pytest.raises(sqlite3.ProgrammingError):
        connection.execute("SELECT 1")
    with app.app_context():
        assert get_db() is not connection
        assert get_db().execute("SELECT value FROM environment_check").fetchone()[0] == "учебный тест"


def test_sqlite_uncommitted_changes_rollback(app):
    with app.app_context():
        get_db().execute("CREATE TABLE sample (value INTEGER)")
        get_db().execute("INSERT INTO sample VALUES (1)")
    with app.app_context():
        assert get_db().execute("SELECT * FROM sample").fetchall() == []


def test_check_db_command(app):
    result = app.test_cli_runner().invoke(args=["check-db"])
    assert result.exit_code == 0
    assert "SQLite: подключение работает." in result.output


def test_prolog_service(app):
    service = PrologService(app.config["KNOWLEDGE_DIR"])
    assert service._engine is None
    assert service.check_connection()
    assert service.check_connection()


def test_prolog_missing_knowledge(tmp_path):
    with pytest.raises(PrologUnavailableError):
        PrologService(tmp_path).check_connection()
