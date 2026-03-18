from __future__ import annotations

from flask import Blueprint, jsonify, request
from flask.views import MethodView

from crawlingJobs.Job.infrastructure import DatabaseJobRepository


FILTERABLE_FIELDS = (
    "page",
    "page_count",
    # Accepted for backward compatibility. Currently ignored by DatabaseJobRepository.
    "loc_mcd",
    "cat_mcls",
    "loc_cd",
    "sort",
)


def _extract_query_params(args) -> dict[str, str]:
    params = {field: args.get(field) for field in FILTERABLE_FIELDS}
    return {field: value for field, value in params.items() if value}


class DatabaseJobIndexView(MethodView):
    def get(self):
        query_params = _extract_query_params(request.args)
        repository = DatabaseJobRepository(params=query_params)
        jobs = list(repository.list_jobs())
        payload: dict[str, object] = {"jobs": [job.to_dict() for job in jobs]}
        if query_params:
            payload["filters"] = query_params
        return jsonify(payload)


job_bp = Blueprint("job", __name__, url_prefix="/job")
job_bp.add_url_rule(
    "/",
    view_func=DatabaseJobIndexView.as_view("job_index"),
    methods=["GET"],
)


@job_bp.post("/by_ids")
def job_by_ids():
    payload = request.get_json(silent=True)
    if payload is None:
        payload = request.form.to_dict()
    if not isinstance(payload, dict):
        payload = {}

    job_ids = payload.get("job_ids")
    if not isinstance(job_ids, list):
        job_ids = []
    job_ids = [jid for jid in job_ids if isinstance(jid, str)]

    repository = DatabaseJobRepository()
    jobs = list(repository.list_jobs_by_job_ids(job_ids=job_ids))
    return jsonify({"jobs": [job.to_dict() for job in jobs]})
