from flask import Flask, request

from ..Job import job_bp
from ..saramin import saramin_bp
from ..user import user_bp


def create_app() -> Flask:
    """Create and configure the Flask application for the crawlingJobs project."""
    app = Flask(__name__, instance_relative_config=False)
    app.register_blueprint(saramin_bp)
    app.register_blueprint(job_bp)
    app.register_blueprint(user_bp)

    @app.after_request
    def _add_cors_headers(response):
        # If the UI is served on a different port, browsers require CORS headers.
        if request.path.startswith("/job/"):
            response.headers.setdefault("Access-Control-Allow-Origin", "*")
            response.headers.setdefault("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            response.headers.setdefault("Access-Control-Allow-Headers", "Accept, Content-Type")
        elif request.path.startswith("/saramin/"):
            response.headers.setdefault("Access-Control-Allow-Origin", "*")
            response.headers.setdefault("Access-Control-Allow-Methods", "GET, OPTIONS")
            response.headers.setdefault("Access-Control-Allow-Headers", "Accept, Content-Type")
        elif request.path.startswith("/user/"):
            response.headers.setdefault("Access-Control-Allow-Origin", "*")
            response.headers.setdefault("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            response.headers.setdefault("Access-Control-Allow-Headers", "Accept, Content-Type")
        return response

    return app
