from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class TempDatabase:
    url: str
    data_dir: Path
    engine: Engine
    session_factory: sessionmaker[Session]


def run_alembic(command: str, database_url: str, data_dir: Path) -> None:
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url
    env["DATA_DIR"] = str(data_dir)
    env["SECRET_KEY"] = "test-secret"
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *command.split()],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise AssertionError(
            f"alembic {command} failed\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )


def create_temp_database(tmp_path: Path) -> TempDatabase:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    database_url = f"sqlite:///{(data_dir / 'test.db').as_posix()}"
    run_alembic("upgrade head", database_url, data_dir)
    return open_database(database_url, data_dir)


def open_database(database_url: str, data_dir: Path) -> TempDatabase:
    engine = create_engine(database_url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()

    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)
    return TempDatabase(
        url=database_url,
        data_dir=data_dir,
        engine=engine,
        session_factory=factory,
    )


def schema_names(database_url: str, kind: str) -> set[str]:
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            rows = connection.exec_driver_sql(
                "SELECT name FROM sqlite_master WHERE type = ?", (kind,)
            )
            return {row[0] for row in rows}
    finally:
        engine.dispose()
