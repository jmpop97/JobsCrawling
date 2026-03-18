from __future__ import annotations

import re
import sys
from pathlib import Path

from sqlalchemy import create_engine, text

BASE_DIR = Path(__file__).resolve().parent.parent
# When executed as `python scripts/apply_migrations.py`, Python sets sys.path[0] to
# the scripts directory, so the project root isn't importable by default.
sys.path.insert(0, str(BASE_DIR))

from crawlingJobs.config.database import build_database_uri, load_configuration  # noqa: E402


MIGRATION_PATHS = [
    BASE_DIR / "crawlingJobs" / "Job" / "migrations",
    BASE_DIR / "crawlingJobs" / "saramin" / "migrations",
    BASE_DIR / "crawlingJobs" / "user" / "migrations",
]


def _strip_sql_comments(sql: str) -> str:
    # Remove /* ... */ block comments (non-greedy, across lines).
    sql = re.sub(r"/\\*.*?\\*/", "", sql, flags=re.DOTALL)
    # Remove MySQL-style line comments: -- ... and # ...
    sql = re.sub(r"^[ \\t]*--.*?$", "", sql, flags=re.MULTILINE)
    sql = re.sub(r"^[ \\t]*#.*?$", "", sql, flags=re.MULTILINE)
    return sql


def apply_migrations(uri: str) -> None:
    migration_files: list[Path] = []
    for path in MIGRATION_PATHS:
        if not path.exists():
            continue
        migration_files.extend(
            sorted(path.glob("*.sql"))
        )
    if not migration_files:
        print("실행할 SQL 마이그레이션 파일이 없습니다.")
        return

    engine = create_engine(uri)
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                    filename VARCHAR(255) NOT NULL,
                    applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (id),
                    UNIQUE KEY uq_schema_migrations_filename (filename)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                """
            )
        )
        for migration in migration_files:
            already_applied = connection.execute(
                text("SELECT 1 FROM schema_migrations WHERE filename = :filename LIMIT 1"),
                {"filename": migration.name},
            ).scalar()
            if already_applied:
                print(f"{migration.name} 스킵 (이미 적용됨).")
                continue

            raw_sql = migration.read_text(encoding="utf-8")
            print(f"{migration.name} 실행...")
            sql = _strip_sql_comments(raw_sql).strip()
            statements = [stmt.strip() for stmt in sql.split(";") if stmt.strip()]
            for statement in statements:
                connection.execute(text(statement))
            connection.execute(
                text("INSERT INTO schema_migrations (filename) VALUES (:filename)"),
                {"filename": migration.name},
            )
    print("마이그레이션 완료.")


def main() -> None:
    load_configuration()
    try:
        uri = build_database_uri()
    except EnvironmentError as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)
    apply_migrations(uri)


if __name__ == "__main__":
    main()
