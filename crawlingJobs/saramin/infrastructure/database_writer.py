from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Iterable

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from crawlingJobs.config.database import build_database_uri, load_configuration
from ..domain.job import Job


@dataclass(frozen=True)
class PersistResult:
    saved: int
    skipped: int


class SaraminDatabaseWriter:
    """Persist Saramin jobs into the relational tables.

    Note: `jobs.id` is AUTO_INCREMENT (surrogate key).
    We use `jobs.job_id` (unique) to make writes idempotent via upsert.
    """

    def __init__(self, *, engine: Engine | None = None) -> None:
        load_configuration()
        self._engine = engine or create_engine(build_database_uri())

    def save_jobs(self, jobs: Iterable[Job]) -> PersistResult:
        saved = 0
        skipped = 0
        with self._engine.begin() as connection:
            for job in jobs:
                raw_job_id = (job.job_id or "").strip()
                if not raw_job_id:
                    skipped += 1
                    continue
                # Namespace job ids to avoid collisions across sources.
                job_id = "saramin_" + raw_job_id

                posted = self._parse_posted(job.posted)
                deadline = self._parse_deadline(job.deadline)

                # Determine whether this is a new row before upsert.
                # We only increment `saved` for newly inserted jobs.
                existing_job_pk = connection.execute(
                    text("SELECT id FROM jobs WHERE job_id = :job_id"),
                    {"job_id": job_id},
                ).scalar()

                result = connection.execute(
                    text(
                        """
                        INSERT INTO jobs (job_id, title, company, link, posted, deadline)
                        VALUES (:job_id, :title, :company, :link, :posted, :deadline) AS new
                        ON DUPLICATE KEY UPDATE
                            job_id = new.job_id,
                            title = new.title,
                            company = new.company,
                            link = new.link,
                            posted = new.posted,
                            deadline = new.deadline,
                            updated_at = CURRENT_TIMESTAMP
                        """
                    ),
                    {
                        "job_id": job_id,
                        "title": job.title,
                        "company": job.company,
                        "link": job.link or None,
                        "posted": posted,
                        "deadline": deadline,
                    },
                )

                was_new = (
                    existing_job_pk is None
                    # MySQL drivers typically report 1 for insert, 2 for duplicate-update.
                    # When rowcount is unavailable, fall back to the existence check above.
                    and (result.rowcount is None or result.rowcount == 1)
                )
                if was_new:
                    saved += 1
                else:
                    skipped += 1

                # Resolve the surrogate PK for normalized tables.
                job_pk = existing_job_pk
                if not job_pk:
                    job_pk = connection.execute(
                        text("SELECT id FROM jobs WHERE job_id = :job_id"),
                        {"job_id": job_id},
                    ).scalar()
                if not job_pk:
                    skipped += 1
                    continue

                # Replace normalized values (best-effort; keep it simple and consistent).
                connection.execute(
                    text("DELETE FROM job_locations WHERE job_id = :job_id"),
                    {"job_id": job_pk},
                )
                connection.execute(
                    text("DELETE FROM job_careers WHERE job_id = :job_id"),
                    {"job_id": job_pk},
                )
                connection.execute(
                    text("DELETE FROM job_tags WHERE job_id = :job_id"),
                    {"job_id": job_pk},
                )

                locations = self._split_normalized(job.location)
                if locations:
                    connection.execute(
                        text(
                            "INSERT INTO job_locations (job_id, location) VALUES (:job_id, :location)"
                        ),
                        [{"job_id": job_pk, "location": loc} for loc in locations],
                    )

                careers = self._split_normalized(job.career)
                if careers:
                    connection.execute(
                        text("INSERT INTO job_careers (job_id, career) VALUES (:job_id, :career)"),
                        [{"job_id": job_pk, "career": career} for career in careers],
                    )

                tags = [tag.strip() for tag in job.tags if tag and tag.strip()]
                if tags:
                    connection.execute(
                        text("INSERT INTO job_tags (job_id, tag) VALUES (:job_id, :tag)"),
                        [{"job_id": job_pk, "tag": tag} for tag in tags],
                    )

        return PersistResult(saved=saved, skipped=skipped)

    @staticmethod
    def _split_normalized(value: str) -> list[str]:
        value = (value or "").strip()
        if not value:
            return []
        # JobRepository readers join with " / ", so prefer splitting on that exact delimiter.
        parts = [part.strip() for part in value.split(" / ")]
        return [part for part in parts if part]

    @classmethod
    def _parse_deadline(cls, value: str) -> date | None:
        value = (value or "").strip()
        if not value:
            return None
        if any(token in value for token in ("상시", "채용시", "마감시")):
            return None

        match = re.search(r"(\d{1,2})\.(\d{1,2})", value)
        if not match:
            return None
        month = int(match.group(1))
        day = int(match.group(2))

        today = date.today()
        try:
            candidate = date(today.year, month, day)
        except ValueError:
            return None

        # Deadlines are typically in the future; if it's already past, assume next year.
        if candidate < today:
            try:
                candidate = date(today.year + 1, month, day)
            except ValueError:
                return None
        return candidate

    @classmethod
    def _parse_posted(cls, value: str) -> date | None:
        value = (value or "").strip()
        if not value:
            return None

        today = date.today()
        if "오늘" in value:
            return today
        if "어제" in value:
            return today - timedelta(days=1)

        match_days = re.search(r"(\d+)\s*일\s*전", value)
        if match_days:
            days = int(match_days.group(1))
            return today - timedelta(days=days)

        match = re.search(r"(\d{1,2})\.(\d{1,2})", value)
        if match:
            month = int(match.group(1))
            day = int(match.group(2))
            try:
                candidate = date(today.year, month, day)
            except ValueError:
                return None
            # Posted dates are typically in the past; if it's in the future, assume previous year.
            if candidate > today:
                try:
                    candidate = date(today.year - 1, month, day)
                except ValueError:
                    return None
            return candidate

        # e.g. "3시간 전 등록" -> same day.
        if "시간" in value and "전" in value:
            return today

        return None
