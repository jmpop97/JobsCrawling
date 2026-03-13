from flask import Flask

from ..Job import job_bp
from ..saramin import saramin_bp


def create_app() -> Flask:
    """Create and configure the Flask application for the crawlingJobs project."""
    app = Flask(__name__, instance_relative_config=False)
    app.register_blueprint(saramin_bp)
    app.register_blueprint(job_bp)
    return app
