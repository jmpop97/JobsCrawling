from collections.abc import Iterable

from ..domain.job import Job
from ..domain.repository import JobRepository


class InMemoryJobRepository(JobRepository):
    def __init__(self) -> None:
        self._jobs: list[Job] = [
            Job(
                job_id="mock-1",
                title="Entry-level Web Scraper",
                company="Internal",
                location="Remote",
                career="신입 · 정규직",
                education="학력무관",
                link="",
                posted="등록 준비중",
                deadline="~미정",
                tags=("scraping", "entry"),
            ),
            Job(
                job_id="mock-2",
                title="ETL Engineer",
                company="Internal",
                location="Seoul",
                career="경력 · 정규직",
                education="학사 이상",
                link="",
                posted="등록 준비중",
                deadline="~미정",
                tags=("etl", "data"),
            ),
        ]

    def list_jobs(self) -> Iterable[Job]:
        return list(self._jobs)
