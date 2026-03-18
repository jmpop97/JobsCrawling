import logging
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from crawlingJobs.project import create_app
from crawlingJobs.config.database import load_configuration
from crawlingJobs.saramin.infrastructure.saramin_repository import SaraminJobRepository
from crawlingJobs.saramin.interfaces.routes import get_persist_payload
from scripts.apply_migrations import main as apply_migrations_main

logging.getLogger("werkzeug").setLevel(logging.INFO)

load_configuration()
app = create_app()


def _start_static_ui_server(*, port: int, host: str = "127.0.0.1") -> None:
    html_dir = Path(__file__).resolve().parent / "html"
    if not html_dir.exists():
        logging.getLogger(__name__).warning("html directory not found: %s", html_dir)
        return

    handler = partial(SimpleHTTPRequestHandler, directory=str(html_dir))
    httpd = ThreadingHTTPServer((host, port), handler)
    thread = Thread(target=httpd.serve_forever, name="static-ui-server", daemon=True)
    thread.start()
    logging.getLogger(__name__).info("static UI server: http://%s:%s (dir=%s)", host, port, html_dir)


def _get_crawling_from_saramin() -> None:
    # Best-effort: don't prevent the server from starting if crawling/persist fails.
    pages=5
    for page in range (1,pages+1):
        try:
            repository = SaraminJobRepository(params={"page": page})
            payload=get_persist_payload(repository, {})
            if payload.get("persist").get("skipped"):
                break
        except Exception:
            logging.getLogger(__name__).exception("startup get_persist_payload failed")


def main() -> None:
    # Ensure the DB schema is up to date before serving requests.
    # This keeps local/dev usage simple: `python main.py` just works.

    apply_migrations_main()
    _get_crawling_from_saramin()

    # Optional: serve ./html on a different port for local viewing/sharing.
    # Default: UI_PORT is 8000 (set UI_PORT=0 to disable).
    ui_port_raw = os.environ.get("UI_PORT")
    if ui_port_raw is None:
        ui_port_raw = "8000"
    ui_port_raw = ui_port_raw.strip()
    if ui_port_raw and ui_port_raw != "0":
        try:
            ui_port = int(ui_port_raw)
        except ValueError:
            ui_port = 0
        if ui_port > 0:
            _start_static_ui_server(port=ui_port, host=os.environ.get("UI_HOST", "127.0.0.1"))
        else:
            logging.getLogger(__name__).warning("invalid UI_PORT=%r (expected int > 0, or 0 to disable)", ui_port_raw)

    port = int(os.environ.get("PORT", "5000"))
    host = os.environ.get("HOST", "0.0.0.0")
    app.run(debug=True, use_reloader=False, host=host, port=port)


if __name__ == "__main__":
    main()
