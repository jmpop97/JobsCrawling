# crawlingJobs API

## 개요
`/saramin/` 엔드포인트는 Saramin의 `/zf_user/jobs/list/domestic` 검색 결과를 가져와 DDD 계층을 통해 JSON으로 반환합니다. `saramin` 패키지 안의 도메인/애플리케이션/인프라 계층이 Scraper 역할을 하고, `Job` 패키지는 기존 `Job` 경로를 지키기 위해 Saramin 블루프린트를 재노출합니다.

## 엔드포인트
- **URL:** `/saramin/`
- **HTTP 메서드:** `GET`
- **응답 형식:** `application/json`
- **인증:** 없음

### 쿼리 파라미터
| 파라미터 | 설명 | 기본값 |
|----------|------|--------|
| `page` | Saramin 페이지 번호 | `1` |
| `loc_mcd` | 지역 메인 코드 | `101000` |
| `cat_mcls` | 카테고리 그룹 | `2` |
| `loc_cd` | 지역 상세 코드 | `102500` |
| `page_count` | 페이지당 결과 수 | `50` |
| `sort` | 정렬 (`RL`=최근 등록순) | `RL` |

지정한 값은 그대로 Saramin에 전달되며, 응답의 `filters` 키에도 반영됩니다. 값이 없으면 기본값이 사용됩니다.

### 성공 응답 예시
```json
{
  "jobs": [
    {
      "id": "53069063",
      "title": "보안(출입)시스템 분야/정보통신설비/기술자 정규직 채용",
      "company": "(주)디앤에스테크놀로지",
      "location": "서울전체 외",
      "career": "신입 · 경력 · 정규직",
      "education": "고졸↑",
      "link": "https://www.saramin.co.kr/zf_user/jobs/relay/view?view_type=list&rec_idx=53069063",
      "posted": "1시간 전 수정",
      "deadline": "D-2",
      "tags": ["유지보수", "기술영업", "영업관리", "영업직", "영업MD"]
    }
  ],
  "filters": {
    "page": "2"
  }
}
```

`jobs`는 Saramin에서 수집된 일자리 목록이며, 항목이 없으면 빈 배열로 반환됩니다. 필터를 전달하지 않으면 `filters` 키는 생략됩니다.

### 예시 curl 요청
```bash
curl 'http://127.0.0.1:5000/saramin/?page=2&loc_mcd=101000&cat_mcls=2&loc_cd=102500'
```

이 요청은 Saramin에 같은 조건으로 조회하고, 받은 HTML을 파싱한 JSON을 반환합니다.
