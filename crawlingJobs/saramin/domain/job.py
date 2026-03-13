from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Union


@dataclass(frozen=True)
class Job:
    job_id: str
    title: str
    company: str
    location: str
    career: str
    education: str
    link: str
    posted: str
    deadline: str
    tags: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Union[str, List[str]]]:
        return {
            "job_id": self.job_id,
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "career": self.career,
            "education": self.education,
            "link": self.link,
            "posted": self.posted,
            "deadline": self.deadline,
            "tags": list(self.tags),
        }
