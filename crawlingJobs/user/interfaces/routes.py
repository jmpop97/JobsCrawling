from __future__ import annotations

from http import HTTPStatus
from pathlib import Path

from flask import Blueprint, jsonify, request, send_from_directory

from crawlingJobs.user.infrastructure import (
    UnknownJobError,
    UserAlreadyExistsError,
    UserJobRepository,
    UserRepository,
    UserJobStatus,
)
from crawlingJobs.user.infrastructure.user_repository import coerce_credentials


user_bp = Blueprint("user", __name__, url_prefix="/user")


def _html_user_dir() -> Path:
    # repo_root/html/user
    return Path(__file__).resolve().parents[3] / "html" / "user"


@user_bp.get("/login")
def login_page():
    return send_from_directory(_html_user_dir(), "login.html")

@user_bp.get("/login.html")
def login_page_html():
    return send_from_directory(_html_user_dir(), "login.html")


@user_bp.get("/signup")
def signup_page():
    return send_from_directory(_html_user_dir(), "signup.html")

@user_bp.get("/signup.html")
def signup_page_html():
    return send_from_directory(_html_user_dir(), "signup.html")


@user_bp.post("/signup")
def signup():
    payload = request.get_json(silent=True)
    if payload is None:
        payload = request.form.to_dict()
    user_id, pwd = coerce_credentials(payload)
    if not user_id or not pwd:
        return (
            jsonify({"ok": False, "error": "id/pwd required"}),
            HTTPStatus.BAD_REQUEST,
        )

    try:
        UserRepository().create_user(user_id=user_id, password=pwd)
    except UserAlreadyExistsError:
        return (
            jsonify({"ok": False, "error": "id already exists"}),
            HTTPStatus.CONFLICT,
        )
    return jsonify({"ok": True, "id": user_id})


@user_bp.post("/login")
def login():
    payload = request.get_json(silent=True)
    if payload is None:
        payload = request.form.to_dict()
    user_id, pwd = coerce_credentials(payload)
    if not user_id or not pwd:
        return (
            jsonify({"ok": False, "error": "id/pwd required"}),
            HTTPStatus.BAD_REQUEST,
        )

    ok = UserRepository().verify_user(user_id=user_id, password=pwd)
    if not ok:
        return (
            jsonify({"ok": False, "error": "invalid credentials"}),
            HTTPStatus.UNAUTHORIZED,
        )
    return jsonify({"ok": True, "id": user_id})


@user_bp.route("/health", methods=["GET"])
def health():
    # Convenience endpoint for debugging nginx proxy / CORS wiring.
    return jsonify({"ok": True})


def _coerce_user_job_payload(payload: dict[str, object] | None) -> tuple[str, str, str, bool]:
    payload = payload or {}
    user_id = payload.get("id")
    job_id = payload.get("job_id")
    action = payload.get("action")
    enabled = payload.get("enabled", True)

    user_id = user_id if isinstance(user_id, str) else ""
    job_id = job_id if isinstance(job_id, str) else ""
    action = action if isinstance(action, str) else ""
    enabled = bool(enabled)
    return user_id.strip(), job_id.strip(), action.strip(), enabled


@user_bp.post("/job/mark")
def mark_user_job():
    payload = request.get_json(silent=True)
    if payload is None:
        payload = request.form.to_dict()
    user_id, job_id, action, enabled = _coerce_user_job_payload(payload)
    if not user_id or not job_id or action not in ("applied", "viewed", "bookmarked"):
        return (
            jsonify(
                {
                    "ok": False,
                    "error": "required: id, job_id, action in {applied, viewed, bookmarked}",
                }
            ),
            HTTPStatus.BAD_REQUEST,
        )

    if UserRepository().get_user(user_id=user_id) is None:
        return jsonify({"ok": False, "error": "unknown user id"}), HTTPStatus.NOT_FOUND

    try:
        UserJobRepository().set_action(
            user_id=user_id,
            job_id=job_id,
            action=action,  # type: ignore[arg-type]
            enabled=enabled,
        )
        status = UserJobRepository().get_status(user_id=user_id, job_id=job_id)
    except UnknownJobError:
        return jsonify({"ok": False, "error": "unknown job_id"}), HTTPStatus.NOT_FOUND

    return jsonify({"ok": True, "id": user_id, "job_id": job_id, "status": _status_to_dict(status)})


def _status_to_dict(status: UserJobStatus) -> dict[str, bool]:
    return {"applied": bool(status.applied), "viewed": bool(status.viewed), "bookmarked": bool(status.bookmarked)}


@user_bp.get("/job/status")
def get_user_job_status():
    user_id = (request.args.get("id") or request.args.get("user_id") or "").strip()
    job_id = (request.args.get("job_id") or "").strip()
    if not user_id or not job_id:
        return jsonify({"ok": False, "error": "required: id, job_id"}), HTTPStatus.BAD_REQUEST

    if UserRepository().get_user(user_id=user_id) is None:
        return jsonify({"ok": False, "error": "unknown user id"}), HTTPStatus.NOT_FOUND

    try:
        status = UserJobRepository().get_status(user_id=user_id, job_id=job_id)
    except UnknownJobError:
        return jsonify({"ok": False, "error": "unknown job_id"}), HTTPStatus.NOT_FOUND

    return jsonify({"ok": True, "id": user_id, "job_id": job_id, "status": _status_to_dict(status)})


@user_bp.post("/job/status/batch")
def get_user_job_status_batch():
    payload = request.get_json(silent=True)
    if payload is None:
        payload = request.form.to_dict()

    user_id = payload.get("id") if isinstance(payload, dict) else None
    job_ids = payload.get("job_ids") if isinstance(payload, dict) else None

    user_id = user_id if isinstance(user_id, str) else ""
    if not isinstance(job_ids, list):
        job_ids = []

    user_id = user_id.strip()
    job_ids = [jid for jid in job_ids if isinstance(jid, str)]
    if not user_id:
        return jsonify({"ok": False, "error": "required: id, job_ids"}), HTTPStatus.BAD_REQUEST

    if UserRepository().get_user(user_id=user_id) is None:
        return jsonify({"ok": False, "error": "unknown user id"}), HTTPStatus.NOT_FOUND

    statuses = UserJobRepository().get_status_batch(user_id=user_id, job_ids=job_ids)
    return jsonify(
        {
            "ok": True,
            "id": user_id,
            "statuses": {jid: _status_to_dict(status) for jid, status in statuses.items()},
        }
    )


@user_bp.get("/job/bookmarked")
def list_user_bookmarked_jobs():
    user_id = (request.args.get("id") or request.args.get("user_id") or "").strip()
    if not user_id:
        return jsonify({"ok": False, "error": "required: id"}), HTTPStatus.BAD_REQUEST

    if UserRepository().get_user(user_id=user_id) is None:
        return jsonify({"ok": False, "error": "unknown user id"}), HTTPStatus.NOT_FOUND

    limit_raw = (request.args.get("limit") or "").strip()
    try:
        limit = int(limit_raw) if limit_raw else 2000
    except ValueError:
        limit = 2000

    jobs = UserJobRepository().list_bookmarked_jobs(user_id=user_id, limit=limit)
    return jsonify({"ok": True, "id": user_id, "jobs": jobs})


@user_bp.get("/job/applied")
def list_user_applied_jobs():
    user_id = (request.args.get("id") or request.args.get("user_id") or "").strip()
    if not user_id:
        return jsonify({"ok": False, "error": "required: id"}), HTTPStatus.BAD_REQUEST

    if UserRepository().get_user(user_id=user_id) is None:
        return jsonify({"ok": False, "error": "unknown user id"}), HTTPStatus.NOT_FOUND

    limit_raw = (request.args.get("limit") or "").strip()
    try:
        limit = int(limit_raw) if limit_raw else 2000
    except ValueError:
        limit = 2000

    jobs = UserJobRepository().list_applied_jobs(user_id=user_id, limit=limit)
    return jsonify({"ok": True, "id": user_id, "jobs": jobs})
