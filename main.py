import logging

from crawlingJobs.project import create_app

logging.getLogger("werkzeug").setLevel(logging.INFO)

app = create_app()


def main() -> None:
    # Ensure the DB schema is up to date before serving requests.
    # This keeps local/dev usage simple: `python main.py` just works.
    from scripts.apply_migrations import main as apply_migrations_main

    apply_migrations_main()
    app.run(debug=True, use_reloader=False)


if __name__ == "__main__":
    main()
