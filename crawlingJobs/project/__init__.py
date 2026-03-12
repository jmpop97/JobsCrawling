from flask import Flask

from ..Job import job_bp


def create_app() -> Flask:
    """Create and configure the Flask application for the crawlingJobs project."""
    app = Flask(__name__, instance_relative_config=False)
    app.register_blueprint(job_bp)
    return app
