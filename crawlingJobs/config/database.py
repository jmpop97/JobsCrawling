from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_ENV = BASE_DIR / ".env.default"
OVERRIDE_ENV = BASE_DIR / ".env"


def load_configuration() -> None:
    load_dotenv(DEFAULT_ENV, override=False)
    load_dotenv(OVERRIDE_ENV, override=True)


def build_database_uri() -> str:
    env_uri = os.environ.get("JOB_DATABASE_URI")
    if env_uri:
        return env_uri

    missing = [
        name
        for name in (
            "JOB_DB_USER",
            "JOB_DB_PASSWORD",
            "JOB_DB_HOST",
            "JOB_DB_PORT",
            "JOB_DB_NAME",
        )
        if not os.environ.get(name)
    ]
    if missing:
        raise EnvironmentError(
            "환경 변수 누락: " + ", ".join(missing)
        )

    return (
        f"mysql+pymysql://"
        f"{os.environ['JOB_DB_USER']}:{os.environ['JOB_DB_PASSWORD']}@"
        f"{os.environ['JOB_DB_HOST']}:{os.environ['JOB_DB_PORT']}/"
        f"{os.environ['JOB_DB_NAME']}"
    )
