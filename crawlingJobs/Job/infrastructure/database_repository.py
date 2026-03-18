from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from crawlingJobs.config.database import build_database_uri, load_configuration
from ..domain import Job, JobRepository


class DatabaseJobRepository(JobRepository):
    """Read job listings directly from the relational jobs tables."""

    DEFAULT_PAGE = 1
    DEFAULT_PAGE_COUNT = 10
    MAX_PAGE_COUNT = 200
    DELIMITER = "|||"

    def __init__(
        self,
        *,
        params: Mapping[str, str] | None = None,
        engine: Engine | None = None,
    ) -> None:
        self._params = dict(params or {})
        load_configuration()
        self._engine = engine or create_engine(build_database_uri())

    def list_jobs(self) -> Iterable[Job]:
        limit = self._per_page
        offset = (self._page - 1) * limit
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
            FROM jobs j
            ORDER BY
                CAST(
                    IF(INSTR(j.job_id, '_') > 0, SUBSTRING_INDEX(j.job_id, '_', -1), j.job_id)
                    AS UNSIGNED
                ) DESC,
                j.job_id DESC
            LIMIT :limit
            OFFSET :offset
            """
        )
        params = {
            "limit": limit,
            "offset": offset,
            "sep": self.DELIMITER,
        }
        with self._engine.connect() as connection:
            records = connection.execute(query, params).mappings().all()
        return [self._record_to_job(record) for record in records]

    def list_jobs_by_job_ids(self, *, job_ids: list[str]) -> Iterable[Job]:
        job_ids = [jid.strip() for jid in job_ids if isinstance(jid, str) and jid.strip()]
        if not job_ids:
            return []

        placeholders = ", ".join([f":jid_{i}" for i in range(len(job_ids))])
        query = text(
            f"""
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
            FROM jobs j
            WHERE j.job_id IN ({placeholders})
            ORDER BY
                CAST(
                    IF(INSTR(j.job_id, '_') > 0, SUBSTRING_INDEX(j.job_id, '_', -1), j.job_id)
                    AS UNSIGNED
                ) DESC,
                j.job_id DESC
            """
        )
        params: dict[str, object] = {"sep": self.DELIMITER}
        for i, jid in enumerate(job_ids):
            params[f"jid_{i}"] = jid
        with self._engine.connect() as connection:
            records = connection.execute(query, params).mappings().all()
        return [self._record_to_job(record) for record in records]

    def _record_to_job(self, record: Mapping[str, Any]) -> Job:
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

        return Job(
            job_id=(record.get("job_id") or str(record["id"])),
            title=record["title"] or "",
            company=record["company"] or "",
            location=" / ".join(self._split(record["locations"])),
            career=" / ".join(self._split(record["careers"])),
            education="",
            link=record["link"] or "",
            posted=posted,
            deadline=deadline,
            tags=tuple(self._split(record["tags"])),
        )

    @property
    def _page(self) -> int:
        return self._parse_positive_int(self._params.get("page"), self.DEFAULT_PAGE)

    @property
    def _per_page(self) -> int:
        return self._parse_positive_int(
            self._params.get("page_count"),
            self.DEFAULT_PAGE_COUNT,
            maximum=self.MAX_PAGE_COUNT,
        )

    @classmethod
    def _split(cls, value: str | None) -> list[str]:
        if not value:
            return []
        return [
            segment
            for segment in value.split(cls.DELIMITER)
            if segment
        ]

    @staticmethod
    def _parse_positive_int(
        value: str | None,
        default: int,
        *,
        minimum: int = 1,
        maximum: int | None = None,
    ) -> int:
        if value is None:
            parsed = default
        else:
            try:
                parsed = int(value)
            except ValueError:
                parsed = default
        parsed = max(parsed, minimum)
        if maximum is not None:
            parsed = min(parsed, maximum)
        return parsed
