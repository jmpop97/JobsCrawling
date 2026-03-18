# crawlingJobs API

## GET /job/

### 개요
`/job/`은 Saramin에서 수집해 `jobs`, `job_locations`, `job_careers`, `job_tags` 테이블에 넣은 데이터를 조회하는 엔드포인트로, 기존 `Job` 앱의 경로를 그대로 유지하기 위한 호환용 블루프린트입니다. `created_at` 역순으로 정렬된 결과를 반환하며, 페이지네이션 인자만 지원합니다.

### 엔드포인트
- **URL:** `/job/`
- **HTTP 메서드:** `GET`
- **응답 형식:** `application/json`
- **인증:** 없음

### 쿼리 파라미터
| 파라미터 | 설명 | 기본값 | 제약 |
|----------|------|--------|------|
| `page` | 조회할 페이지 번호 | `1` | 양수 정수, 1 미만이면 1로 클램프 |
| `page_count` | 한 번에 반환할 항목 수 | `10` | 양수 정수, 최대 `200`. 범위를 벗어나면 기본값 또는 최대값으로 조정 |

잘못된 값을 넘기거나 숫자가 아닌 값을 보내면 각각 디폴트 값(또는 최대값)으로 되돌립니다. `page`와 `page_count`를 포함한 쿼리를 전달하면 응답에 전달한 값 그대로 `filters` 객체로 드러나고, 쿼리 파라미터가 하나도 없으면 `filters` 키 자체가 생략됩니다.

> 참고: `loc_mcd`, `cat_mcls`, `loc_cd`, `sort` 등의 쿼리는 로직상 수용하지만, 현재 데이터 저장소에서는 무시되어 페이지네이션에 영향을 주지 않습니다.

### 응답 구조
- `jobs`: `Job` 객체 배열. `Job`은 다음 키를 포함합니다.
  - `job_id` (문자열): Jobs 테이블의 `job_id`.
  - `title`, `company`: 각각 `jobs.title`, `jobs.company`.
  - `location`: `job_locations` 테이블에 있는 location들을 ` / `로 연결한 문자열.
  - `career`: `job_careers.career` 값을 ` / `로 연결한 문자열.
  - `education`: 현재 비워져 있으며 항상 빈 문자열입니다.
  - `link`: `jobs.link`.
  - `posted`, `deadline`: `DATE` 컬럼을 ISO 8601 (`YYYY-MM-DD`) 문자열로 표현하되 `NULL`이면 빈 문자열.
  - `tags`: `job_tags.tag`들을 배열로 나열. 없으면 빈 배열.
- `filters` (선택): 요청한 `page`/`page_count`를 문자열로 그대로 담은 객체. 기본값을 사용했거나 쿼리를 전달하지 않으면 생략됩니다.

데이터는 `DatabaseJobRepository`가 연결한 MySQL 인스턴스에서 가져오며, `LIMIT`/`OFFSET`을 `page` 및 `page_count`로 제어합니다. 응답은 세부 처리 없이 `JobQueryService`가 각 `Job` 객체를 `dict`로 변환해서 반환합니다.

### 성공 응답 예시
```json
{
  "jobs": [
    {
      "job_id": "53069063",
      "title": "보안(출입)시스템 분야/정보통신설비/기술자 정규직 채용",
      "company": "(주)디앤에스테크놀로지",
      "location": "서울전체 외",
      "career": "신입 · 경력 · 정규직",
      "education": "",
      "link": "https://www.saramin.co.kr/zf_user/jobs/relay/view?view_type=list&rec_idx=53069063",
      "posted": "2026-03-01",
      "deadline": "2026-03-15",
      "tags": ["유지보수", "기술영업", "영업관리", "영업직", "영업MD"]
    }
  ],
  "filters": {
    "page": "2",
    "page_count": "25"
  }
}
```

### 예시 curl 요청
```bash
curl 'http://127.0.0.1:5000/job/?page=2&page_count=25'
```

이 호출은 `page=2`, `page_count=25`를 그대로 `filters`에 메타로 노출하고, `jobs` 배열에는 25개의 레코드를 채워서 반환합니다.
