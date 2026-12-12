from __future__ import annotations

from sqlalchemy import text

from app.config import Settings
from app.core.security import create_session_token, decode_session_token, hash_password, verify_password
from app.db import engine


def test_sqlite_pragmas_are_enabled() -> None:
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
        assert str(connection.execute(text("PRAGMA journal_mode")).scalar_one()).lower() == "wal"
        assert connection.execute(text("PRAGMA busy_timeout")).scalar_one() == 5000


def test_secret_is_generated_and_reused(monkeypatch, tmp_path) -> None:
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'secret-test.db').as_posix()}")

    first = Settings.load()
    second = Settings.load()

    assert first.secret_key
    assert first.secret_key == second.secret_key
    secret_file = tmp_path / "secret_key"
    assert secret_file.exists()
    assert secret_file.read_text(encoding="utf-8") == first.secret_key


def test_password_and_session_primitives() -> None:
    password_hash = hash_password("correct horse battery staple")
    assert verify_password(password_hash, "correct horse battery staple")
    assert not verify_password(password_hash, "wrong password")

    token = create_session_token(42, "session-secret")
    assert decode_session_token(token, "session-secret") == 42
