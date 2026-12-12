"""One SQLite connection per Flask application context."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from threading import RLock

from flask import current_app, g

_schema_lock = RLock()


def get_db():
    if "db" not in g:
        path = current_app.config["DATABASE"]
        connection = None
        try:
            if str(path) != ":memory:":
                Path(path).parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(str(path), timeout=5)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            connection.create_function("casefold", 1, lambda value: str(value).casefold(), deterministic=True)
        except (OSError, sqlite3.Error):
            if connection is not None:
                connection.close()
            # Reuse the safe storage 503 handler; never expose filesystem paths.
            raise sqlite3.OperationalError("Database storage unavailable") from None
        g.db = connection
    return g.db


def close_db(error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


@contextmanager
def transaction(connection, *, write=False):
    connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
    try:
        yield connection
        connection.commit()
    except BaseException:
        connection.rollback()
        raise


def ensure_schema():
    """Non-destructive, explicit/lazy schema install; get_db itself stays unchanged."""
    with _schema_lock:
        return _ensure_schema_locked()


def _ensure_schema_locked():
    connection = get_db()
    version = connection.execute("PRAGMA user_version").fetchone()[0]
    if version == 1:
        return connection
    if version != 0:
        raise sqlite3.DatabaseError("Unsupported schema version")
    existing = connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
    if existing:
        if connection.execute("PRAGMA user_version").fetchone()[0] == 1:
            return connection
        raise sqlite3.DatabaseError("Unversioned nonempty database requires review")
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    try:
        connection.executescript("BEGIN IMMEDIATE;\n" + schema + "\nPRAGMA user_version=1;\nCOMMIT;")
    except BaseException:
        connection.rollback()
        raise
    return connection


def init_app(app):
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_db_command():
        import click

        ensure_schema()
        click.echo("SQLite: схема версии 1 готова, существующие данные сохранены.")

    @app.cli.command("seed-demo")
    def seed_demo_command():
        import click

        from services.records import seed_demo
        count = seed_demo(app.extensions["record_service"])
        click.echo(f"Создано вымышленных пациентов: {count}.")

    @app.cli.command("check-db")
    def check_db():
        """Open the configured database without creating domain tables."""
        import click

        get_db().execute("SELECT 1").fetchone()
        click.echo("SQLite: подключение работает.")
