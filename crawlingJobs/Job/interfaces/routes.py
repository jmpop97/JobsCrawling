from flask import Blueprint

from crawlingJobs.Job.infrastructure import DatabaseJobRepository
from crawlingJobs.saramin.interfaces.routes import register_job_routes


def _database_repository_factory(filters: dict[str, str]) -> DatabaseJobRepository:
    return DatabaseJobRepository(params=filters)


job_bp = Blueprint("job", __name__, url_prefix="/job")
register_job_routes(job_bp, repository_factory=_database_repository_factory)
