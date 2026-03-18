# crawlingJobs

crawlingJobs은 Flask 기반의 Saramin 데이터 수집 서비스 템플릿으로, `/saramin` 블루프린트를 제공하는 `saramin` 앱을 `crawlingJobs.project` 패키지의 팩토리에서 등록합니다.

## 구조
- `crawlingJobs/project` – `create_app()` 팩토리와 Flask 애플리케이션 설정.
- `crawlingJobs/saramin/domain` – `Job` 엔터티와 `JobRepository` 추상 인터페이스를 정의합니다.
- `crawlingJobs/saramin/application` – 도메인 리포지토리를 조합해 데이터 조회를 캡슐화하는 `JobQueryService`를 제공합니다.
- `crawlingJobs/saramin/interfaces` – HTTP 요청을 받아 `JobQueryService`를 호출하는 블루프린트를 정의합니다.
- `crawlingJobs/saramin/infrastructure` – Saramin 목록 조회 및 테스트용 메모리 저장소 같은 `JobRepository` 구현체를 둡니다.
- `crawlingJobs/Job` – `saramin` 패키지를 그대로 재노출해 기존 `Job` 앱 경로를 유지합니다.
- `main.py` – 로컬에서 앱을 실행하기 위한 진입점입니다.

## 실행하기

### 로컬 (Python/venv)
1. `python -m venv .venv` (필요한 경우 가상환경을 생성)
2. `.\.venv\Scripts\activate` (Windows PowerShell에서)
3. `pip install -r requirements.txt` (`requests`, `beautifulsoup4`도 함께 설치됩니다)
4. `python main.py`

`python main.py`는 서버를 띄우기 전에 DB 마이그레이션을 먼저 실행합니다. (이미 적용된 마이그레이션은 스킵)

실행 후 접속:
- API:
  - `GET http://127.0.0.1:5000/job/?page=1&page_count=10`
  - `GET http://127.0.0.1:5000/saramin/?page=1&page_count=10`

### HTML UI (8000 포트)
`main.py`가 `html/` 폴더를 정적 서버로 같이 띄웁니다. (기본: `8000`, 끄려면 `UI_PORT=0`)

접속:
- `http://127.0.0.1:8000/search/job.html?api_origin=http://127.0.0.1:5000`

직접 정적 서버를 띄우고 싶으면:
- `python -m http.server 8000 -d html`
- 접속: `http://127.0.0.1:8000/search/job.html?api_origin=http://127.0.0.1:5000`

## Saramin 연동
- `SaraminJobRepository`가 기본 헤더와 쿼리 파라미터로 Saramin을 조회하고 BeautifulSoup으로 `div.list_item`을 파싱합니다.
- 추출한 정보는 `Job` 엔터티로 전환되며, `JobQueryService`가 `job_id`, `title`, `company`, `location`, `career`, `education`, `link`, `posted`, `deadline`, `tags`를 포함하는 JSON 구조로 변환합니다.
- 자세한 API contract는 [API.md](./API.md)를 참고하세요.

## 엔드포인트

- `GET /saramin/`
  - Saramin에서 실시간으로 목록을 조회해 JSON으로 반환합니다.
  - 지원 쿼리: `page`, `loc_mcd`, `cat_mcls`, `loc_cd`, `page_count`, `sort`
  - `persist=1`을 주면 조회한 결과를 DB(`jobs` 등)에 저장합니다.
- `GET /job/`
  - DB에 저장된 `jobs`, `job_locations`, `job_careers`, `job_tags`를 조회합니다.
  - 페이지네이션만 지원합니다: `page`, `page_count`

## 개발 팁
- 다른 블루프린트를 추가하려면 `crawlingJobs.project.create_app()`에서 등록하세요.
- Flask 설정이 필요하면 `create_app()` 내부에서 `config.from_*`를 호출해 주세요.

## 데이터베이스 마이그레이션

- `JOB_DB_USER`, `JOB_DB_PASSWORD`, `JOB_DB_HOST`, `JOB_DB_PORT`, `JOB_DB_NAME` 환경 변수에 각각 유저/비밀번호/호스트/포트/데이터베이스를 지정하세요. `JOB_DATABASE_URI`가 필요하면 앱 시작 시 해당 값들로 조합해서 생성하세요.
- `crawlingJobs/Job/migrations/` 아래 SQL을 적용하면 `jobs` 테이블과 함께 `career`, `tag`, `location` 값을 별도 `job_careers`, `job_tags`, `job_locations` 테이블로 정규화한 구조가 준비됩니다.
- `jobs.id`는 내부 surrogate key(`AUTO_INCREMENT`)이고, 외부 식별자는 `jobs.job_id`(`UNIQUE`)입니다. Saramin 저장 시 `job_id`는 `saramin_<raw_id>` 형태로 들어갑니다.
- 상세한 CLI 명령은 `crawlingJobs/Job/migrations/README.md`를 참고하고, Saramin과 공통 상황은 `crawlingJobs/saramin/migrations/README.md`를 참고하세요.

### 파이썬으로 마이그레이션 실행

1. `.env`를 실제 값으로 채우고 `.env.default`에 정의된 기본 구성과 함께 두 파일을 보관합니다.
2. 의존성을 설치한 뒤 `python scripts/apply_migrations.py`를 실행하면 각 `.sql` 파일이 순서대로 데이터베이스에 적용됩니다.
3. 스크립트는 `schema_migrations` 테이블로 적용 이력을 관리해, 재실행해도 이미 적용된 파일은 스킵합니다.
4. `JOB_DATABASE_URI`가 설정되어 있으면 그대로 쓰고, 없으면 `JOB_DB_*` 값들을 조합해 커넥션 문자열을 구성합니다.

## Docker

1. `docker compose up --build`로 Flask 앱과 MySQL을 함께 띄웁니다.
2. 앱(API)은 호스트의 `http://127.0.0.1:5000`로 노출됩니다. (Compose에서 `5000:5000` 포트 매핑)
3. HTML UI는 별도 `ui`(nginx) 컨테이너로 호스트의 `http://127.0.0.1:8000`에 노출됩니다. (Compose에서 `8000:80` 포트 매핑, `/job/`, `/saramin/`은 앱으로 프록시)

접속:
- HTML UI: `http://127.0.0.1:8000/search/job.html`
- API:
  - `GET http://127.0.0.1:5000/job/?page=1&page_count=10`
  - `GET http://127.0.0.1:5000/saramin/?page=1&page_count=10`

중지:
- `docker compose down`
