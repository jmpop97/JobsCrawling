from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from crawlingJobs.config.database import build_database_uri, load_configuration


@dataclass(frozen=True)
class UserRecord:
    user_id: str
    pwd_hash: str


class UserRepository:
    def __init__(self, *, engine: Engine | None = None) -> None:
        load_configuration()
        self._engine = engine or create_engine(build_database_uri())

    def create_user(self, *, user_id: str, password: str) -> None:
        pwd_hash = generate_password_hash(password)
        stmt = text("INSERT INTO users (id, pwd) VALUES (:id, :pwd)")
        try:
            with self._engine.begin() as connection:
                connection.execute(stmt, {"id": user_id, "pwd": pwd_hash})
        except IntegrityError as exc:
            # MySQL duplicate primary key/unique constraint.
            raise UserAlreadyExistsError(user_id) from exc

    def get_user(self, *, user_id: str) -> UserRecord | None:
        stmt = text("SELECT id, pwd FROM users WHERE id = :id LIMIT 1")
        with self._engine.connect() as connection:
            row = connection.execute(stmt, {"id": user_id}).mappings().first()
        if not row:
            return None
        return UserRecord(user_id=str(row["id"]), pwd_hash=str(row["pwd"]))

    def verify_user(self, *, user_id: str, password: str) -> bool:
        record = self.get_user(user_id=user_id)
        if record is None:
            return False
        return check_password_hash(record.pwd_hash, password)


class UserAlreadyExistsError(Exception):
    def __init__(self, user_id: str) -> None:
        super().__init__(f"user already exists: {user_id}")
        self.user_id = user_id


def coerce_credentials(payload: Mapping[str, object] | None) -> tuple[str, str]:
    if not payload:
        return "", ""
    user_id = payload.get("id")
    pwd = payload.get("pwd")
    user_id = user_id if isinstance(user_id, str) else ""
    pwd = pwd if isinstance(pwd, str) else ""
    return user_id.strip(), pwd

