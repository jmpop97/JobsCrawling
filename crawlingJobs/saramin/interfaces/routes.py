from __future__ import annotations

from typing import Callable, Optional

from flask import Blueprint, jsonify, request
from flask.views import MethodView

from ..domain.repository import JobRepository
from ..infrastructure.database_writer import SaraminDatabaseWriter
from ..infrastructure.saramin_repository import SaraminJobRepository

saramin_bp = Blueprint("saramin", __name__, url_prefix="/saramin")

FILTERABLE_FIELDS = (
    "page",
    "loc_mcd",
    "cat_mcls",
    "loc_cd",
    "page_count",
    "sort",
)


class SaraminJobView(MethodView):
    def __init__(
        self,
        repository_factory: Callable[[dict[str, str]], JobRepository],
    ) -> None:
        self._repository_factory = repository_factory

    def get(self):
        query_params = {
            field: request.args.get(field)
            for field in FILTERABLE_FIELDS
        }
        query_params = {
            field: value
            for field, value in query_params.items()
            if value
        }
        repository = self._repository_factory(query_params)
        jobs = list(repository.list_jobs())
        payload: dict[str, object] = {"saramin": [job.to_dict() for job in jobs]}
        persist_requested = _truthy(request.args.get("persist"))
        if persist_requested and isinstance(repository, SaraminJobRepository):
            try:
                result = SaraminDatabaseWriter().save_jobs(jobs)
                payload["persist"] = {
                    "requested": True,
                    "saved": result.saved,
                    "skipped": result.skipped,
                }
            except Exception as exc:  # noqa: BLE001 - surface error without breaking crawl response
                payload["persist"] = {
                    "requested": True,
                    "saved": 0,
                    "skipped": 0,
                    "error": str(exc),
                }
        elif persist_requested:
            payload["persist"] = {
                "requested": True,
                "saved": 0,
                "skipped": 0,
                "error": "persist는 /saramin/ 엔드포인트에서만 지원합니다.",
            }

        if query_params:
            payload["filters"] = query_params
        return jsonify(payload)


def _default_repository_factory(filters: dict[str, str]) -> JobRepository:
    return SaraminJobRepository(params=filters)


def _truthy(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def register_job_routes(
    blueprint: Blueprint,
    repository_factory: Callable[[dict[str, str]], JobRepository],
    *,
    url: str = "/",
    endpoint: Optional[str] = None,
) -> None:
    endpoint_name = endpoint or f"{blueprint.name}_index"
    blueprint.add_url_rule(
        url,
        view_func=SaraminJobView.as_view(
            endpoint_name,
            repository_factory=repository_factory,
        ),
        methods=["GET"],
    )


register_job_routes(
    saramin_bp,
    repository_factory=_default_repository_factory,
)
