# Policy 모델 변수 설명

`backend/app/models/policy.py`의 `Policy` 클래스는 데이터베이스에 입법예고안 정보를 저장하는 테이블 구조를 정의합니다.

## 전체 구조

```python
class Policy(Base):
    __tablename__ = "policies"  # 데이터베이스 테이블 이름
```

## 필드 설명

### 1. 기본 식별자

#### `id` (Integer, Primary Key)
- **타입**: `Integer`
- **설명**: 데이터베이스 내부 식별자 (자동 증가)
- **예시**: `1`, `2`, `3` ...
- **용도**: 데이터베이스에서 레코드를 고유하게 식별

#### `policy_id` (String, Unique)
- **타입**: `String`
- **설명**: 입법예고안의 고유 ID (크롤링 시 받아온 ID)
- **제약**: `unique=True` - 중복 불가
- **예시**: `"2024-001"`, `"ogLmPpSeq_12345"`
- **용도**: 외부 시스템(입법예고 사이트)에서 사용하는 정책 ID

---

### 2. 기본 정보

#### `title` (String)
- **타입**: `String`
- **설명**: 입법예고안 제목
- **제약**: `nullable=False` - 필수
- **예시**: `"교통요금 인상안"`, `"건강보험료 조정안"`
- **용도**: 정책 목록에서 표시되는 제목

#### `department` (String)
- **타입**: `String`
- **설명**: 입법예고안을 발의한 부처/기관
- **제약**: `nullable=False` - 필수
- **예시**: `"서울시"`, `"보건복지부"`, `"기획재정부"`
- **용도**: 어떤 기관에서 발의했는지 표시

#### `category` (String)
- **타입**: `String`
- **설명**: 정책 카테고리
- **제약**: `nullable=False` - 필수
- **예시**: `"세금"`, `"복지"`, `"교통"`, `"보건"`, `"교육"`, `"환경"`, `"고용"`
- **용도**: 정책 분류 및 필터링

#### `subcategory` (String, Optional)
- **타입**: `String`
- **설명**: 정책 세부 카테고리
- **제약**: `nullable=True` - 선택사항
- **예시**: `"지하철 요금"`, `"건강보험료"`, `"소득세"`
- **용도**: 더 세밀한 분류

---

### 3. 날짜 정보

#### `announcement_date` (Date)
- **타입**: `Date`
- **설명**: 입법예고안 공고일
- **제약**: `nullable=False` - 필수
- **형식**: `YYYY-MM-DD`
- **예시**: `2024-01-15`
- **용도**: 최신순 정렬, 공고일 표시

#### `comment_deadline` (Date)
- **타입**: `Date`
- **설명**: 의견 수렴 마감일
- **제약**: `nullable=False` - 필수
- **형식**: `YYYY-MM-DD`
- **예시**: `2024-02-15`
- **용도**: 마감일 알림, D-day 계산

---

### 4. 내용 정보

#### `content` (Text)
- **타입**: `Text` (긴 텍스트 저장 가능)
- **설명**: 입법예고안 전체 본문 내용
- **제약**: `nullable=True` - 선택사항 (크롤링 실패 시 없을 수 있음)
- **예시**: `"현행 지하철 기본요금: 1,250원\n개정 지하철 기본요금: 1,400원..."`
- **용도**: 
  - 상세 페이지에서 전체 내용 표시
  - RAG 시스템에서 유사도 검색
  - LLM으로 요약 생성

#### `summary` (Text)
- **타입**: `Text`
- **설명**: 입법예고안 요약 (LLM으로 자동 생성)
- **제약**: `nullable=True` - 선택사항 (자동 생성)
- **예시**: `"지하철 기본요금을 1,250원에서 1,400원으로 인상합니다. 월 60회 이용 시 월 9천원 추가 지출이 예상됩니다."`
- **용도**: 
  - 목록에서 간단히 보여주기
  - 상세 페이지 상단 요약

---

### 5. 구조화된 데이터

#### `effective_period` (JSON)
- **타입**: `JSON` (딕셔너리 형태)
- **설명**: 정책 적용 기간
- **제약**: `nullable=True`
- **형식**: JSON 객체
- **예시**: 
  ```json
  {
    "start": "2024-03-01",
    "end": "2024-12-31"
  }
  ```
- **용도**: 정책이 언제부터 언제까지 적용되는지 표시

#### `variables` (JSON)
- **타입**: `JSON` (딕셔너리 형태)
- **설명**: 정책 변수 (LLM이 추출한 구조화된 정보)
- **제약**: `nullable=True`
- **형식**: JSON 객체
- **예시**: 
  ```json
  {
    "category": "세금",
    "tax_items": ["LPG 세율"],
    "baseline_values": {"lpg_tax": 275},
    "reform_values": {"lpg_tax": 247.5},
    "target_groups": ["LPG 사용 가구"],
    "formula": "세율 * 사용량"
  }
  ```
- **용도**: 
  - 시뮬레이션 엔진에서 계산에 사용
  - 정책 분석 및 비교

#### `raw_data` (JSON)
- **타입**: `JSON`
- **설명**: 크롤링한 원본 데이터 (전체 응답)
- **제약**: `nullable=True`
- **용도**: 
  - 디버깅
  - 원본 데이터 보존
  - 나중에 필요한 정보 추가 추출

---

### 6. 사용자 반응

#### `support_count` (Integer)
- **타입**: `Integer`
- **설명**: 찬성 투표 수
- **기본값**: `0`
- **예시**: `150`
- **용도**: 
  - 추천순 정렬에 사용
  - 인기도 표시

#### `oppose_count` (Integer)
- **타입**: `Integer`
- **설명**: 반대 투표 수
- **기본값**: `0`
- **예시**: `30`
- **용도**: 
  - 인기도 계산
  - 지지율 표시

---

### 7. 시스템 메타데이터

#### `created_at` (DateTime)
- **타입**: `DateTime` (타임존 포함)
- **설명**: 레코드 생성 시각
- **기본값**: 현재 시각 (자동 설정)
- **예시**: `2024-01-15 10:30:45+09:00`
- **용도**: 데이터 관리, 생성 순서 추적

#### `updated_at` (DateTime)
- **타입**: `DateTime` (타임존 포함)
- **설명**: 레코드 마지막 수정 시각
- **기본값**: 업데이트 시 자동 갱신
- **예시**: `2024-01-20 14:20:10+09:00`
- **용도**: 데이터 관리, 최종 수정 시간 추적

---

## 실제 데이터 예시

```python
policy = Policy(
    id=1,
    policy_id="2024-001",
    title="교통요금 인상안",
    department="서울시",
    category="교통",
    subcategory="지하철 요금",
    announcement_date=date(2024, 1, 15),
    comment_deadline=date(2024, 2, 15),
    content="현행 지하철 기본요금: 1,250원\n개정 지하철 기본요금: 1,400원...",
    summary="지하철 기본요금을 1,250원에서 1,400원으로 인상합니다.",
    effective_period={
        "start": "2024-03-01",
        "end": None
    },
    variables={
        "category": "교통",
        "tax_items": ["지하철 요금"],
        "baseline_values": {"base_fare": 1250},
        "reform_values": {"base_fare": 1400},
        "target_groups": ["서울시 지하철 이용객"]
    },
    raw_data={
        "ogLmPpSeq": "12345",
        "ogLmPpNm": "교통요금 인상안",
        # ... 원본 데이터 전체
    },
    support_count=150,
    oppose_count=30,
    created_at=datetime(2024, 1, 15, 10, 0, 0),
    updated_at=datetime(2024, 1, 20, 14, 20, 10)
)
```

## 사용 패턴

### 1. 정책 목록 조회
```python
# 최신순
policies = db.query(Policy).order_by(Policy.announcement_date.desc()).all()

# 추천순
policies = db.query(Policy).order_by(Policy.support_count.desc()).all()
```

### 2. 카테고리별 필터링
```python
policies = db.query(Policy).filter(Policy.category == "교통").all()
```

### 3. 정책 상세 조회
```python
policy = db.query(Policy).filter(Policy.policy_id == "2024-001").first()
```

### 4. 요약 자동 생성
```python
if not policy.summary and policy.content:
    # LLM으로 요약 생성
    policy.summary = generate_summary(policy.content)
    db.commit()
```

## 주의사항

1. **`policy_id`는 고유해야 함**: 같은 정책을 중복 저장하지 않도록 주의
2. **`content`는 큰 데이터**: 텍스트가 매우 길 수 있으므로 `Text` 타입 사용
3. **`summary` 자동 생성**: 크롤링 시 생성되지 않으면 상세 조회 시 자동 생성
4. **JSON 필드**: `effective_period`, `variables`, `raw_data`는 JSON 형식으로 저장

## 데이터베이스 스키마

실제 PostgreSQL 테이블 구조:

```sql
CREATE TABLE policies (
    id SERIAL PRIMARY KEY,
    policy_id VARCHAR UNIQUE NOT NULL,
    title VARCHAR NOT NULL,
    department VARCHAR NOT NULL,
    category VARCHAR NOT NULL,
    subcategory VARCHAR,
    announcement_date DATE NOT NULL,
    comment_deadline DATE NOT NULL,
    content TEXT,
    summary TEXT,
    effective_period JSONB,
    variables JSONB,
    raw_data JSONB,
    support_count INTEGER DEFAULT 0,
    oppose_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE
);
```

