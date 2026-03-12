from crawlingJobs.project import create_app


app = create_app()


def main() -> None:
    app.run(debug=True, use_reloader=False)


if __name__ == "__main__":
    main()
