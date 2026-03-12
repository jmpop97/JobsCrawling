from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable

from .job import Job


class JobRepository(ABC):
    @abstractmethod
    def list_jobs(self) -> Iterable[Job]:
        ...
