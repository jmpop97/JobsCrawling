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
1. `python -m venv .venv` (필요한 경우 가상환경을 생성)
2. `.\.venv\Scripts\activate` (Windows PowerShell에서)
3. `pip install -r requirements.txt` (`requests`, `beautifulsoup4`도 함께 설치됩니다)
4. `python main.py`

블루프린트는 `http://127.0.0.1:5000/saramin/`에서 Saramin의 `/zf_user/jobs/list/domestic` 검색 결과를 가져와 JSON으로 응답하며, `page`, `loc_mcd`, `cat_mcls`, `loc_cd`, `page_count`, `sort` 쿼리 파라미터를 그대로 `filters` 키로 노출합니다.

## Saramin 연동
- `SaraminJobRepository`가 기본 헤더와 쿼리 파라미터로 Saramin을 조회하고 BeautifulSoup으로 `div.list_item`을 파싱합니다.
- 추출한 정보는 `Job` 엔터티로 전환되며, `JobQueryService`가 `id`, `title`, `company`, `location`, `career`, `education`, `link`, `posted`, `deadline`, `tags`를 포함하는 JSON 구조로 변환합니다.
- `/job/` 엔드포인트에 `?page=2&loc_mcd=101000&cat_mcls=2&loc_cd=102500`처럼 쿼리를 붙이면 해당 조건을 기반으로 데이터를 가져옵니다.
- 자세한 API contract는 [API.md](./API.md)를 참고하세요.

## 개발 팁
- 다른 블루프린트를 추가하려면 `crawlingJobs.project.create_app()`에서 등록하세요.
- Flask 설정이 필요하면 `create_app()` 내부에서 `config.from_*`를 호출해 주세요.
