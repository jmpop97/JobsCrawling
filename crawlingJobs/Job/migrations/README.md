# Job 패키지 마이그레이션

1. `.env.default`와 실제 값을 담은 `.env`를 준비한 뒤, `JOB_DB_*` 환경 변수가 올바르게 설정되어 있는지 확인하세요.
2. `crawlingJobs/Job/migrations/0001_create_jobs_table.sql` 파일을 각 환경에 맞는 MySQL 서버로 적용합니다. 예:
   ```bash
   mysql --host=${JOB_DB_HOST} --user=${JOB_DB_USER} --password=${JOB_DB_PASSWORD} ${JOB_DB_NAME} < crawlingJobs/Job/migrations/0001_create_jobs_table.sql
   ```
3. `SHOW TABLES;`와 `DESCRIBE jobs;`로 테이블과 JSON 컬럼(`tags`, `location`, `career`)이 생성되었는지 확인하세요.

필요하면 `python scripts/apply_migrations.py`를 실행하면 위 SQL 파일이 자동으로 순차 실행됩니다.
