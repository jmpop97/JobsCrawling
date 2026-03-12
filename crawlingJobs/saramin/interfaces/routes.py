from typing import Callable

from flask import Blueprint, jsonify, request
from flask.views import MethodView

from ..application.services import JobQueryService
from ..domain.repository import JobRepository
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
        service = JobQueryService(repository)
        payload = {"jobs": service.list_jobs()}
        if query_params:
            payload["filters"] = query_params
        return jsonify(payload)


def _default_repository_factory(filters: dict[str, str]) -> JobRepository:
    return SaraminJobRepository(params=filters)


saramin_bp.add_url_rule(
    "/",
    view_func=SaraminJobView.as_view(
        "index",
        repository_factory=_default_repository_factory,
    ),
    methods=["GET"]
)
