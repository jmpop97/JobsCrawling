from __future__ import annotations

from typing import Any, Callable, Optional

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
        query_params = _extract_query_params(request.args)
        repository = self._repository_factory(query_params)
        payload = get_persist_payload(repository, query_params)
        return jsonify(payload)


def _extract_query_params(args) -> dict[str, str]:
    params = {
        field: args.get(field)
        for field in FILTERABLE_FIELDS
    }
    return {field: value for field, value in params.items() if value}


def get_persist_payload(repository, query_params) -> dict[str, object] | None:
    jobs = list(repository.list_jobs())
    persist_payload = {}
    try:
        result = SaraminDatabaseWriter().save_jobs(jobs)
        persist_payload = {
            "requested": True,
            "saved": result.saved,
            "skipped": result.skipped,
        }
    except Exception as exc:  # noqa: BLE001 - surface error without breaking crawl response
        persist_payload = {
            "requested": True,
            "saved": 0,
            "skipped": 0,
            "error": str(exc),
        }
    payload = _build_payload(
        jobs=jobs,
        query_params=query_params,
        persist=persist_payload,
    )
    print(persist_payload)
    return payload


# Backward compatibility for earlier typo usages.
_get_persist_payload = get_persist_payload


def _build_payload(
    *,
    query_params: dict[str, str],
    jobs: list[Any],
    persist: dict[str, object] | None = None,
) -> dict[str, object]:
    payload: dict[str, object] = {"saramin": [job.to_dict() for job in jobs]}
    if persist is not None:
        payload["persist"] = persist
    if query_params:
        payload["filters"] = query_params
    return payload


def _default_repository_factory(filters: dict[str, str]) -> JobRepository:
    return SaraminJobRepository(params=filters)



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
