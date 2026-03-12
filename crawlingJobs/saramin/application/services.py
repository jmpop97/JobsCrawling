from typing import List, Union

from ..domain.repository import JobRepository


class JobQueryService:
    def __init__(self, repository: JobRepository) -> None:
        self._repository = repository

    def list_jobs(self) -> List[dict[str, Union[str, List[str]]]]:
        return [
            job.to_dict()
            for job in self._repository.list_jobs()
        ]
