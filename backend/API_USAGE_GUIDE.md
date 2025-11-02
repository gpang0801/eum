# API 사용 가이드

모든 입법예고안을 크롤링하고, 최신순/추천순으로 나열하며, 개인 맞춤 설명을 제공하는 전체 플로우입니다.

## 전체 플로우

1. **크롤링 및 인덱싱**: 모든 입법예고안 본문 크롤링 → DB 저장 → RAG 벡터 스토어 구축
2. **정책 목록 조회**: 최신순/추천순으로 정책 목록 조회
3. **정책 상세 조회**: 클릭 시 요약 정보 제공
4. **개인 맞춤 설명**: 사용자 정보 입력 시 개인화된 설명 제공

## 1. 크롤링 및 인덱싱

모든 입법예고안을 크롤링하여 DB에 저장하고 RAG 벡터 스토어를 구축합니다.

### API 호출
```bash
POST /api/policies/crawl-and-index
```

**파라미터:**
- `max_pages` (선택): 최대 크롤링할 페이지 수 (기본: 10)
- `delay` (선택): 요청 간 지연 시간 초 (기본: 0.5)

**예시:**
```bash
curl -X POST "http://localhost:8000/api/policies/crawl-and-index" \
  -H "Content-Type: application/json" \
  -d '{
    "max_pages": 50,
    "delay": 0.3
  }'
```

**응답:**
```json
{
  "message": "크롤링 및 인덱싱 완료",
  "crawled_count": 150,
  "indexed_count": 150,
  "total_list_items": 150
}
```

## 2. 정책 목록 조회

최신순 또는 추천순으로 정책 목록을 조회합니다.

### API 호출
```bash
GET /api/policies/?sort=latest&limit=20&offset=0
```

**파라미터:**
- `sort` (선택): 정렬 기준
  - `latest`: 최신순 (공고일 기준 내림차순) - **기본값**
  - `recommended`: 추천순 (지지율 높은 순)
- `category` (선택): 카테고리 필터 (예: "교통", "세금", "복지")
- `limit` (선택): 페이지당 항목 수 (기본: 20)
- `offset` (선택): 페이지 오프셋 (기본: 0)

**예시:**

최신순 조회:
```bash
curl "http://localhost:8000/api/policies/?sort=latest&limit=20"
```

추천순 조회:
```bash
curl "http://localhost:8000/api/policies/?sort=recommended&limit=20"
```

카테고리별 필터링:
```bash
curl "http://localhost:8000/api/policies/?category=교통&sort=latest"
```

**응답:**
```json
[
  {
    "id": 1,
    "policy_id": "2024-001",
    "title": "교통요금 인상안",
    "department": "서울시",
    "category": "교통",
    "announcement_date": "2024-01-15",
    "comment_deadline": "2024-02-15",
    "summary": "지하철 기본요금을 1,250원에서 1,400원으로 인상...",
    "support_count": 150,
    "oppose_count": 30,
    "created_at": "2024-01-15T10:00:00Z"
  },
  ...
]
```

## 3. 정책 상세 조회

특정 정책의 상세 정보와 요약을 조회합니다.

### API 호출
```bash
GET /api/policies/{policy_id}
```

**예시:**
```bash
curl "http://localhost:8000/api/policies/2024-001"
```

**응답:**
```json
{
  "id": 1,
  "policy_id": "2024-001",
  "title": "교통요금 인상안",
  "department": "서울시",
  "category": "교통",
  "announcement_date": "2024-01-15",
  "comment_deadline": "2024-02-15",
  "content": "전체 본문 내용...",
  "summary": "지하철 기본요금을 1,250원에서 1,400원으로 인상합니다. 월 60회 이용 시 월 9천원 추가 지출이 예상됩니다.",
  "effective_period": {
    "start": "2024-03-01",
    "end": null
  },
  "variables": {...},
  "support_count": 150,
  "oppose_count": 30
}
```

**참고:** 요약이 없으면 자동으로 생성되어 DB에 저장됩니다.

## 4. 개인 맞춤 설명

사용자 정보를 입력하면 개인에게 와닿는 설명을 제공합니다.

### API 호출
```bash
GET /api/policies/{policy_id}/personalized?age=25&gender=남&occupation=학생&region=서울
```

**파라미터 (모두 선택사항):**
- `age`: 사용자 나이
- `gender`: 성별 ("남", "여")
- `occupation`: 직업
- `region`: 거주 지역 (시/도)
- `monthly_income`: 월평균 소득 (만원)
- `married`: 결혼 여부 (true/false)
- `military_service`: 군복무 상태 ("유", "무", "복무중")
- `dependents`: 부양가족 수 (자녀 수)

**예시:**

학생 사용자:
```bash
curl "http://localhost:8000/api/policies/2024-001/personalized?age=25&gender=남&occupation=학생&region=서울&monthly_income=0"
```

기혼 직장인:
```bash
curl "http://localhost:8000/api/policies/2024-001/personalized?age=35&gender=남&occupation=직장인&region=서울&monthly_income=500&married=true&dependents=2"
```

**응답:**
```json
{
  "id": 1,
  "policy_id": "2024-001",
  "title": "교통요금 인상안",
  "content": "전체 본문 내용...",
  "summary": "일반 요약...",
  "personalized_summary": "교통요금 인상 시 서울 25대 학생 기준 월 2.8만 원 증가 예상. 대학 통학생의 경우 등록금 외 추가 부담이 발생할 것으로 예상됩니다.",
  "user_profile": {
    "age": 25,
    "gender": "남",
    "occupation": "학생",
    "region": "서울",
    "monthly_income": 0
  },
  ...
}
```

## 웹 브라우저에서 테스트

### 1. 서버 실행
```bash
cd backend
uvicorn app.main:app --reload
```

### 2. API 문서 접속
http://localhost:8000/docs

### 3. 단계별 테스트

#### Step 1: 크롤링 및 인덱싱
- `POST /api/policies/crawl-and-index` 클릭
- "Try it out" → Execute

#### Step 2: 정책 목록 조회
- `GET /api/policies/` 클릭
- `sort` 파라미터 선택:
  - `latest`: 최신순
  - `recommended`: 추천순
- Execute 클릭

#### Step 3: 정책 상세 조회
- `GET /api/policies/{policy_id}` 클릭
- `policy_id` 입력 (예: "2024-001")
- Execute 클릭

#### Step 4: 개인 맞춤 설명
- `GET /api/policies/{policy_id}/personalized` 클릭
- `policy_id` 입력
- 파라미터 입력:
  - `age`: 25
  - `gender`: 남
  - `occupation`: 학생
  - `region`: 서울
- Execute 클릭

## 프론트엔드 연동 예시

### React 컴포넌트 예시

```typescript
// 정책 목록 조회
const getPolicyList = async (sort: 'latest' | 'recommended') => {
  const response = await fetch(
    `http://localhost:8000/api/policies/?sort=${sort}&limit=20`
  );
  return response.json();
};

// 정책 상세 조회
const getPolicy = async (policyId: string) => {
  const response = await fetch(
    `http://localhost:8000/api/policies/${policyId}`
  );
  return response.json();
};

// 개인 맞춤 설명
const getPersonalizedPolicy = async (
  policyId: string,
  userInfo: {
    age?: number;
    gender?: string;
    occupation?: string;
    region?: string;
    // ...
  }
) => {
  const params = new URLSearchParams();
  Object.entries(userInfo).forEach(([key, value]) => {
    if (value !== undefined && value !== null) {
      params.append(key, String(value));
    }
  });
  
  const response = await fetch(
    `http://localhost:8000/api/policies/${policyId}/personalized?${params}`
  );
  return response.json();
};
```

## 전체 워크플로우

```
1. 크롤링 및 인덱싱
   POST /api/policies/crawl-and-index
   ↓
   [모든 입법예고안 DB 저장 + RAG 벡터 스토어 구축]

2. 정책 목록 조회
   GET /api/policies/?sort=latest
   ↓
   [최신순/추천순 정책 목록 반환]

3. 정책 클릭
   GET /api/policies/{policy_id}
   ↓
   [정책 상세 + 요약 정보 반환]

4. 사용자 정보 입력
   GET /api/policies/{policy_id}/personalized?age=25&...
   ↓
   [개인 맞춤 설명 반환]
```

## 주의사항

1. **크롤링 시간**: 모든 입법예고안을 크롤링하는 데 시간이 걸릴 수 있습니다.
2. **API 키**: OpenAI API 키가 `.env` 파일에 설정되어 있어야 합니다.
3. **데이터베이스**: PostgreSQL 데이터베이스가 실행 중이어야 합니다.
4. **첫 실행**: 첫 크롤링 후 벡터 스토어 구축에 시간이 걸릴 수 있습니다.

## 문제 해결

### 크롤링이 안 될 때
- 크롤러 API 엔드포인트 확인
- 네트워크 연결 확인
- 지연 시간(`delay`) 증가

### 개인 맞춤 설명이 생성되지 않을 때
- 벡터 스토어가 구축되어 있는지 확인
- 정책 본문(`content`)이 있는지 확인
- OpenAI API 키 확인

### 정책 목록이 비어있을 때
- 크롤링이 완료되었는지 확인
- DB 연결 확인
- 데이터베이스에 정책이 저장되었는지 확인

