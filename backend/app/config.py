from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path

DEFAULT_DATA_DIR = Path("/data")
DEFAULT_SESSION_MAX_AGE_SECONDS = 7 * 24 * 60 * 60


class ConfigurationError(RuntimeError):
    pass


def _load_or_create_secret(data_dir: Path) -> str:
    env_secret = os.getenv("SECRET_KEY", "").strip()
    if env_secret:
        return env_secret

    secret_path = data_dir / "secret_key"
    if secret_path.exists():
        secret = secret_path.read_text(encoding="utf-8").strip()
        if not secret:
            raise ConfigurationError(f"Secret file is empty: {secret_path}")
        return secret

    secret = secrets.token_urlsafe(32)
    temp_path = data_dir / "secret_key.tmp"
    fd = os.open(temp_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(secret)
    os.replace(temp_path, secret_path)
    try:
        os.chmod(secret_path, 0o600)
    except OSError:
        pass
    return secret


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    secret_key: str
    database_url: str
    seed_demo_data: bool
    session_cookie_name: str = "session"
    session_max_age_seconds: int = DEFAULT_SESSION_MAX_AGE_SECONDS

    @classmethod
    def load(cls) -> "Settings":
        data_dir = Path(os.getenv("DATA_DIR", str(DEFAULT_DATA_DIR)))
        data_dir.mkdir(parents=True, exist_ok=True)
        secret = _load_or_create_secret(data_dir)
        database_url = os.getenv("DATABASE_URL") or f"sqlite:///{(data_dir / 'app.db').as_posix()}"
        seed_demo_data = os.getenv("SEED_DEMO_DATA", "true").strip().lower() in {"1", "true", "yes", "on"}
        return cls(
            data_dir=data_dir,
            secret_key=secret,
            database_url=database_url,
            seed_demo_data=seed_demo_data,
        )


settings = Settings.load()
