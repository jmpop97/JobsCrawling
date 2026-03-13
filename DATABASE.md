# 데이터베이스 스키마

## Jobs 테이블

- **테이블명:** `jobs`
- **목적:** Saramin에서 수집한 공고 정보를 구조화해 저장하고 이후 조회에 활용.

### Jobs 컬럼

| 컬럼        | 타입               | 설명 |
|-------------|--------------------|------|
| `id`        | `BIGINT UNSIGNED`  | 자동 증가 기본키 |
| `job_id`    | `VARCHAR(64)`      | 외부(사람인) 공고 식별자 문자열 (UNIQUE) |
| `title`     | `VARCHAR(512)`     | 공고 제목 |
| `company`   | `VARCHAR(256)`     | 채용 기업명 |
| `link`      | `TEXT`             | 공고 URL |
| `posted`    | `DATE`             | Saramin에서 파싱한 게시일 |
| `deadline`  | `DATE`             | 지원 마감일 |
| `created_at`| `TIMESTAMP`        | `CURRENT_TIMESTAMP`로 자동 설정 |
| `updated_at`| `TIMESTAMP`        | `CURRENT_TIMESTAMP ON UPDATE`로 갱신 |

### 연관 테이블

| 테이블 | 설명 |
|--------|------|
| `job_careers` | `jobs.id`에 연결된 경력/고용 형태(예: “신입 · 정규직”)을 여러 행으로 저장 |
| `job_tags` | `jobs.id`에 연결된 태그 문자열 |
| `job_locations` | `jobs.id`에 연결된 지역 문자열 |

### 저장 방식

- JSON 칼럼이 사라졌으니 `career`, `tags`, `location` 값은 별도 테이블에 행으로 저장하고 필요한 경우 `JOIN` 또는 `GROUP_CONCAT`으로 조합하세요.
- 외래 키로 `jobs.id`를 참조하고 `ON DELETE CASCADE`를 지정했기 때문에 공고를 지우면 관련 값도 따라 삭제됩니다.
- 인덱스 전략은 `job_careers.job_id`, `job_tags.job_id`, `job_locations.job_id`에 기본 키와 함께 키를 만들었고, 필요하면 `career`, `tag`, `location` 컬럼에도 추가 인덱스를 고려할 수 있습니다.
