# User 모델 변수 설명

`backend/app/models/user.py`의 `User` 클래스는 데이터베이스에 사용자 정보를 저장하는 테이블 구조를 정의합니다.

## 전체 구조

```python
class User(Base):
    __tablename__ = "users"  # 데이터베이스 테이블 이름
```

## 필드 설명

### 1. 기본 식별자

#### `id` (Integer, Primary Key)
- **타입**: `Integer`
- **설명**: 데이터베이스 내부 식별자 (자동 증가)
- **예시**: `1`, `2`, `3` ...
- **용도**: 데이터베이스에서 사용자를 고유하게 식별
- **특징**: 다른 테이블(Simulation 등)에서 외래키로 참조

---

### 2. 인증 정보

#### `email` (String, Unique)
- **타입**: `String`
- **설명**: 사용자 이메일 주소 (로그인 ID로 사용)
- **제약**: 
  - `unique=True` - 중복 불가 (한 이메일당 한 계정)
  - `nullable=False` - 필수
  - `index=True` - 빠른 검색을 위한 인덱스
- **예시**: `"user@example.com"`, `"hong@naver.com"`
- **용도**: 
  - 회원가입/로그인 시 사용
  - 이메일로 사용자 식별
- **보안**: 실제 이메일 형식 검증 필요

#### `hashed_password` (String)
- **타입**: `String`
- **설명**: 해시화된 비밀번호 (평문 비밀번호 저장 금지!)
- **제약**: `nullable=False` - 필수
- **예시**: `"$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyY..."` (bcrypt 해시)
- **용도**: 
  - 로그인 시 비밀번호 검증
  - 비밀번호 변경
- **보안 주의사항**:
  - 절대 평문 비밀번호를 저장하지 않음
  - bcrypt, argon2 등 해싱 알고리즘 사용
  - 해시 결과는 길기 때문에 충분한 길이의 String 타입 필요

---

### 3. 기본 사용자 정보

#### `nickname` (String)
- **타입**: `String`
- **설명**: 사용자 닉네임/이름
- **제약**: `nullable=False` - 필수
- **예시**: `"홍길동"`, `"김철수"`, `"민수123"`
- **용도**: 
  - UI에서 사용자 표시
  - 댓글, 게시글 작성 시 작성자 이름
- **참고**: 중복 가능 (같은 닉네임 여러 사용자 가능)

---

### 4. 사용자 프로필 (JSON)

#### `profile` (JSON)
- **타입**: `JSON` (딕셔너리 형태)
- **설명**: 사용자의 상세 프로필 정보 (유연한 구조)
- **기본값**: `{}` (빈 딕셔너리)
- **제약**: `nullable=True` - 선택사항이지만 기본값이 있음
- **예시**: 
  ```json
  {
    "age": 35,
    "gender": "남",
    "married": true,
    "military_service": "유",
    "dependents": 2,
    "region": "서울",
    "monthly_income": 500,
    "occupation": "직장인",
    "spouse": {
      "age": 33,
      "monthly_income": 400
    },
    "children": [
      {"age": 8, "monthly_income": 0},
      {"age": 5, "monthly_income": 0}
    ],
    "tax_year": 2024
  }
  ```
- **용도**: 
  - 개인 맞춤 정책 추천
  - 시뮬레이션 시 사용자 정보 사용
  - 가중치 계산에 활용
- **구조 설명**:
  - **나이/성별**: `age`, `gender` ("남"/"여")
  - **결혼 여부**: `married` (true/false)
  - **군복무**: `military_service` ("유"/"무"/"복무중")
  - **부양가족**: `dependents` (자녀 수)
  - **지역**: `region` (시/도, 예: "서울", "경기")
  - **소득**: `monthly_income` (월평균 소득, 만원 단위)
  - **직업**: `occupation` (예: "학생", "직장인", "자영업")
  - **세무 연도**: `tax_year` (2024, 2025 등)
  - **배우자 정보**: `spouse` 객체 (age, monthly_income)
  - **자녀 정보**: `children` 배열 (각각 age, monthly_income)
- **특징**: 
  - JSON 형식으로 유연하게 확장 가능
  - 새로운 필드 추가 시 코드 수정 최소화
  - 사용자가 선택적으로 정보 입력 가능

---

### 5. 계정 상태

#### `is_active` (Boolean)
- **타입**: `Boolean`
- **설명**: 계정 활성화 여부
- **기본값**: `True` (활성화)
- **예시**: `True`, `False`
- **용도**: 
  - 계정 정지/비활성화 관리
  - 로그인 시 활성화 여부 확인
  - 회원 탈퇴 처리 (즉시 삭제 대신 비활성화)
- **사용 시나리오**:
  - 일반 사용자: `True`
  - 정지된 사용자: `False`
  - 탈퇴한 사용자: `False`

---

### 6. 시스템 메타데이터

#### `created_at` (DateTime)
- **타입**: `DateTime` (타임존 포함)
- **설명**: 계정 생성 시각
- **기본값**: 현재 시각 (자동 설정)
- **예시**: `2024-01-15 10:30:45+09:00`
- **용도**: 
  - 가입 일자 표시
  - 데이터 관리
  - 통계 (신규 가입자 수 등)

#### `updated_at` (DateTime)
- **타입**: `DateTime` (타임존 포함)
- **설명**: 계정 정보 마지막 수정 시각
- **기본값**: 업데이트 시 자동 갱신
- **예시**: `2024-01-20 14:20:10+09:00`
- **용도**: 
  - 최종 수정 시간 추적
  - 데이터 변경 이력 관리

---

## 실제 데이터 예시

### 예시 1: 기본 사용자
```python
user1 = User(
    id=1,
    email="hong@example.com",
    nickname="홍길동",
    hashed_password="$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyY...",
    profile={},  # 프로필 정보 없음
    is_active=True,
    created_at=datetime(2024, 1, 15, 10, 0, 0),
    updated_at=datetime(2024, 1, 15, 10, 0, 0)
)
```

### 예시 2: 상세 프로필이 있는 사용자
```python
user2 = User(
    id=2,
    email="kim@example.com",
    nickname="김철수",
    hashed_password="$2b$12$Xz9K8mN2pLqRvW3dTfGjHYb4cS7tUvNpQx1w...",
    profile={
        "age": 35,
        "gender": "남",
        "married": True,
        "military_service": "유",
        "dependents": 2,
        "region": "서울",
        "monthly_income": 500,
        "occupation": "직장인",
        "tax_year": 2024,
        "spouse": {
            "age": 33,
            "monthly_income": 400
        },
        "children": [
            {"age": 8, "monthly_income": 0},
            {"age": 5, "monthly_income": 0}
        ]
    },
    is_active=True,
    created_at=datetime(2024, 1, 10, 14, 30, 0),
    updated_at=datetime(2024, 1, 20, 16, 45, 0)
)
```

### 예시 3: 학생 사용자
```python
user3 = User(
    id=3,
    email="student@example.com",
    nickname="이영희",
    hashed_password="$2b$12$Ab2Cd3Ef4Gh5Ij6Kl7Mn8No9Pq0Rs1Tu2Vw3...",
    profile={
        "age": 25,
        "gender": "여",
        "married": False,
        "military_service": "무",
        "region": "서울",
        "monthly_income": 0,
        "occupation": "학생",
        "tax_year": 2024
    },
    is_active=True,
    created_at=datetime(2024, 2, 1, 9, 0, 0),
    updated_at=datetime(2024, 2, 1, 9, 0, 0)
)
```

---

## 사용 패턴

### 1. 회원가입
```python
# 비밀번호 해싱
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

hashed = pwd_context.hash("user_password")

# 사용자 생성
new_user = User(
    email="newuser@example.com",
    nickname="새사용자",
    hashed_password=hashed,
    profile={}
)
db.add(new_user)
db.commit()
```

### 2. 로그인 검증
```python
user = db.query(User).filter(User.email == "user@example.com").first()

if user and pwd_context.verify("input_password", user.hashed_password):
    # 로그인 성공
    pass
```

### 3. 프로필 업데이트
```python
user = db.query(User).filter(User.id == user_id).first()

user.profile = {
    "age": 35,
    "gender": "남",
    "married": True,
    # ... 기타 정보
}
db.commit()
```

### 4. 정책 추천에 사용
```python
# profile에서 정보 추출하여 UserProfile 생성
from app.services.policy_rag import UserProfile, FamilyMember

user_profile = UserProfile(
    age=user.profile.get("age"),
    gender=user.profile.get("gender"),
    occupation=user.profile.get("occupation"),
    region=user.profile.get("region"),
    monthly_income=user.profile.get("monthly_income"),
    married=user.profile.get("married"),
    military_service=user.profile.get("military_service"),
    dependents=user.profile.get("dependents")
)

# 추천 받기
recommendations = rag_system.recommend_policies(user_profile)
```

### 5. 계정 비활성화 (탈퇴)
```python
user = db.query(User).filter(User.id == user_id).first()
user.is_active = False  # 삭제 대신 비활성화
db.commit()
```

### 6. 활성 사용자만 조회
```python
active_users = db.query(User).filter(User.is_active == True).all()
```

---

## 데이터베이스 스키마

실제 PostgreSQL 테이블 구조:

```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR UNIQUE NOT NULL,
    nickname VARCHAR NOT NULL,
    hashed_password VARCHAR NOT NULL,
    profile JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE,
    
    -- 인덱스
    CREATE INDEX idx_users_email ON users(email);
);
```

---

## 보안 고려사항

### 1. 비밀번호
- ✅ 평문 비밀번호는 절대 저장하지 않음
- ✅ bcrypt, argon2 등 안전한 해싱 알고리즘 사용
- ✅ 비밀번호 길이, 복잡도 검증 (회원가입 시)

### 2. 이메일
- ✅ 이메일 형식 검증
- ✅ 중복 가입 방지 (unique 제약)
- ✅ 이메일 인증 (선택사항)

### 3. 프로필 정보
- ✅ 개인정보 보호 고려
- ✅ 민감한 정보는 별도 암호화 (선택사항)
- ✅ GDPR 등 규정 준수

---

## 관계 (Relationships)

User 모델은 다른 모델과의 관계를 가집니다:

### Simulation과의 관계
```python
# Simulation 모델에서
user_id = Column(Integer, ForeignKey("users.id"))
user = relationship("User", backref="simulations")

# 사용 예시
user = db.query(User).filter(User.id == 1).first()
user_simulations = user.simulations  # 해당 사용자의 모든 시뮬레이션
```

---

## 주의사항

1. **비밀번호 보안**: `hashed_password`에 평문 비밀번호 저장 금지
2. **이메일 중복**: `unique=True` 제약으로 자동 처리
3. **프로필 구조**: JSON이므로 스키마 변경 없이 필드 추가 가능
4. **계정 삭제**: 실제 삭제 대신 `is_active=False`로 처리 권장
5. **타임존**: `created_at`, `updated_at`는 타임존 포함 (UTC 또는 KST)

---

## 확장 가능성

현재 `profile` 필드가 JSON이므로, 나중에 다음 정보들을 쉽게 추가할 수 있습니다:

- 취미/관심사
- 직업 세부 정보
- 가족 구성원 상세 정보
- 소득 세부 내역
- 지역 세부 정보 (구/동)
- 알림 설정
- 선호 카테고리
- 등등...

