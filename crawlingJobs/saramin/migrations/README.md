# Saramin 패키지 마이그레이션

Saramin 모듈은 Job 패키지의 `jobs` 테이블을 사용하므로 실제 SQL은 `crawlingJobs/Job/migrations` 아래에 존재합니다.

1. Job 패키지의 마이그레이션을 먼저 적용하세요(`crawlingJobs/Job/migrations/README.md` 참조).
2. `python scripts/apply_migrations.py`를 실행하면 Saramin을 포함한 전체 애플리케이션이 접근할 테이블이 준비됩니다.
