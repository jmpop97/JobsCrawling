from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from crawlingJobs.config.database import build_database_uri, load_configuration


UserJobAction = Literal["applied", "viewed", "bookmarked"]


@dataclass(frozen=True)
class UserJobStatus:
    applied: bool
    viewed: bool
    bookmarked: bool


class UnknownJobError(Exception):
    def __init__(self, job_id: str) -> None:
        super().__init__(f"unknown job_id: {job_id}")
        self.job_id = job_id


class UserJobRepository:
    DELIMITER = "|||"

    def __init__(self, *, engine: Engine | None = None) -> None:
        load_configuration()
        self._engine = engine or create_engine(build_database_uri())

    def set_action(
        self,
        *,
        user_id: str,
        job_id: str,
        action: UserJobAction,
        enabled: bool,
    ) -> None:
        job_pk = self._resolve_job_pk(job_id=job_id)
        column = self._action_column(action)

        # One row per (user, job). Toggle by setting timestamp to NOW() or NULL.
        stmt = text(
            f"""
            INSERT INTO user_jobs (user_id, job_pk, {column})
            VALUES (:user_id, :job_pk, IF(:enabled, CURRENT_TIMESTAMP, NULL))
            ON DUPLICATE KEY UPDATE
              {column} = IF(:enabled, CURRENT_TIMESTAMP, NULL),
              updated_at = CURRENT_TIMESTAMP
            """
        )
        with self._engine.begin() as connection:
            connection.execute(
                stmt,
                {"user_id": user_id, "job_pk": job_pk, "enabled": 1 if enabled else 0},
            )

    def get_status(self, *, user_id: str, job_id: str) -> UserJobStatus:
        job_pk = self._resolve_job_pk(job_id=job_id)
        stmt = text(
            """
            SELECT applied_at, viewed_at, bookmarked_at
            FROM user_jobs
            WHERE user_id = :user_id AND job_pk = :job_pk
            LIMIT 1
            """
        )
        with self._engine.connect() as connection:
            row = connection.execute(
                stmt, {"user_id": user_id, "job_pk": job_pk}
            ).mappings().first()
        if not row:
            return UserJobStatus(applied=False, viewed=False, bookmarked=False)
        return UserJobStatus(
            applied=row["applied_at"] is not None,
            viewed=row["viewed_at"] is not None,
            bookmarked=row["bookmarked_at"] is not None,
        )

    def get_status_batch(self, *, user_id: str, job_ids: list[str]) -> dict[str, UserJobStatus]:
        job_ids = [jid.strip() for jid in job_ids if isinstance(jid, str) and jid.strip()]
        if not job_ids:
            return {}

        placeholders = ", ".join([f":jid_{i}" for i in range(len(job_ids))])
        stmt = text(
            f"""
            SELECT j.job_id AS job_id,
                   uj.applied_at AS applied_at,
                   uj.viewed_at AS viewed_at,
                   uj.bookmarked_at AS bookmarked_at
            FROM jobs j
            LEFT JOIN user_jobs uj
              ON uj.job_pk = j.id AND uj.user_id = :user_id
            WHERE j.job_id IN ({placeholders})
            """
        )
        params: dict[str, object] = {"user_id": user_id}
        for i, jid in enumerate(job_ids):
            params[f"jid_{i}"] = jid
        with self._engine.connect() as connection:
            rows = connection.execute(stmt, params).mappings().all()

        out: dict[str, UserJobStatus] = {}
        for row in rows:
            jid = str(row["job_id"])
            out[jid] = UserJobStatus(
                applied=row["applied_at"] is not None,
                viewed=row["viewed_at"] is not None,
                bookmarked=row["bookmarked_at"] is not None,
            )
        # Ensure all requested ids exist in output (unknown ids map to all-false).
        for jid in job_ids:
            out.setdefault(jid, UserJobStatus(applied=False, viewed=False, bookmarked=False))
        return out

    def _resolve_job_pk(self, *, job_id: str) -> int:
        job_id = (job_id or "").strip()
        if not job_id:
            raise UnknownJobError(job_id)
        stmt = text("SELECT id FROM jobs WHERE job_id = :job_id LIMIT 1")
        with self._engine.connect() as connection:
            job_pk = connection.execute(stmt, {"job_id": job_id}).scalar()
        if job_pk is None:
            raise UnknownJobError(job_id)
        return int(job_pk)

    def list_bookmarked_jobs(self, *, user_id: str, limit: int = 2000) -> list[dict[str, object]]:
        """
        Return bookmarked jobs with the same shape as /job/ (jobs list).
        """
        user_id = (user_id or "").strip()
        if not user_id:
            return []

        limit = int(limit) if isinstance(limit, int) else 2000
        limit = max(1, min(limit, 5000))

        query = text(
            """
            SELECT
                j.id,
                j.job_id,
                j.title,
                j.company,
                j.link,
                j.posted,
                j.deadline,
                (
                    SELECT GROUP_CONCAT(location ORDER BY id SEPARATOR :sep)
                    FROM job_locations loc
                    WHERE loc.job_id = j.id
                ) AS locations,
                (
                    SELECT GROUP_CONCAT(career ORDER BY id SEPARATOR :sep)
                    FROM job_careers career
                    WHERE career.job_id = j.id
                ) AS careers,
                (
                    SELECT GROUP_CONCAT(tag ORDER BY id SEPARATOR :sep)
                    FROM job_tags tag
                    WHERE tag.job_id = j.id
                ) AS tags
            FROM user_jobs uj
            JOIN jobs j ON j.id = uj.job_pk
            WHERE uj.user_id = :user_id
              AND uj.bookmarked_at IS NOT NULL
            ORDER BY uj.bookmarked_at DESC
            LIMIT :limit
            """
        )
        params = {"user_id": user_id, "limit": limit, "sep": self.DELIMITER}
        with self._engine.connect() as connection:
            records = connection.execute(query, params).mappings().all()

        out: list[dict[str, object]] = []
        for record in records:
            posted = record["posted"]
            if posted:
                posted = posted.isoformat()
            else:
                posted = ""

            deadline = record["deadline"]
            if deadline:
                deadline = deadline.isoformat()
            else:
                deadline = ""

            out.append(
                {
                    "job_id": (record.get("job_id") or str(record["id"])),
                    "title": record.get("title") or "",
                    "company": record.get("company") or "",
                    "location": " / ".join(self._split(record.get("locations"))),
                    "career": " / ".join(self._split(record.get("careers"))),
                    "education": "",
                    "link": record.get("link") or "",
                    "posted": posted,
                    "deadline": deadline,
                    "tags": self._split(record.get("tags")),
                }
            )
        return out

    def list_applied_jobs(self, *, user_id: str, limit: int = 2000) -> list[dict[str, object]]:
        """
        Return applied jobs with the same shape as /job/ (jobs list).
        """
        user_id = (user_id or "").strip()
        if not user_id:
            return []

        limit = int(limit) if isinstance(limit, int) else 2000
        limit = max(1, min(limit, 5000))

        query = text(
            """
            SELECT
                j.id,
                j.job_id,
                j.title,
                j.company,
                j.link,
                j.posted,
                j.deadline,
                (
                    SELECT GROUP_CONCAT(location ORDER BY id SEPARATOR :sep)
                    FROM job_locations loc
                    WHERE loc.job_id = j.id
                ) AS locations,
                (
                    SELECT GROUP_CONCAT(career ORDER BY id SEPARATOR :sep)
                    FROM job_careers career
                    WHERE career.job_id = j.id
                ) AS careers,
                (
                    SELECT GROUP_CONCAT(tag ORDER BY id SEPARATOR :sep)
                    FROM job_tags tag
                    WHERE tag.job_id = j.id
                ) AS tags
            FROM user_jobs uj
            JOIN jobs j ON j.id = uj.job_pk
            WHERE uj.user_id = :user_id
              AND uj.applied_at IS NOT NULL
            ORDER BY uj.applied_at DESC
            LIMIT :limit
            """
        )
        params = {"user_id": user_id, "limit": limit, "sep": self.DELIMITER}
        with self._engine.connect() as connection:
            records = connection.execute(query, params).mappings().all()

        out: list[dict[str, object]] = []
        for record in records:
            posted = record["posted"]
            if posted:
                posted = posted.isoformat()
            else:
                posted = ""

            deadline = record["deadline"]
            if deadline:
                deadline = deadline.isoformat()
            else:
                deadline = ""

            out.append(
                {
                    "job_id": (record.get("job_id") or str(record["id"])),
                    "title": record.get("title") or "",
                    "company": record.get("company") or "",
                    "location": " / ".join(self._split(record.get("locations"))),
                    "career": " / ".join(self._split(record.get("careers"))),
                    "education": "",
                    "link": record.get("link") or "",
                    "posted": posted,
                    "deadline": deadline,
                    "tags": self._split(record.get("tags")),
                }
            )
        return out

    @classmethod
    def _split(cls, value: str | None) -> list[str]:
        if not value:
            return []
        return [segment for segment in value.split(cls.DELIMITER) if segment]

    @staticmethod
    def _action_column(action: UserJobAction) -> str:
        if action == "applied":
            return "applied_at"
        if action == "viewed":
            return "viewed_at"
        if action == "bookmarked":
            return "bookmarked_at"
        raise ValueError(f"unknown action: {action}")
