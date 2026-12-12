"""Paths are anchored to the project, independent of the current directory."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    DATABASE = BASE_DIR / "instance" / "application.sqlite3"
    KNOWLEDGE_DIR = BASE_DIR / "knowledge"
    MAX_CONTENT_LENGTH = 1024 * 1024
    TRUSTED_HOSTS = ["localhost", "127.0.0.1"]
