# User migrations

`users` 테이블을 위한 SQL 마이그레이션입니다.

- `0001_create_users_table.sql`: `users(id, pwd)` 생성

마이그레이션은 프로젝트 루트에서 `python scripts/apply_migrations.py` 또는 `python main.py` 실행 시 자동 적용됩니다.

