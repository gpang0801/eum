# User API 사용 가이드

## 개요

사용자 회원가입과 프로필 관리를 위한 API입니다.
- **회원가입**: 기본 프로필(나이, 성별, 거주지역, 결혼여부)만 입력
- **추가 프로필**: 나중에 시뮬레이션을 위해 추가 정보 입력 가능

## API 엔드포인트

### 1. 회원가입 (기본 프로필만)

```http
POST /api/users/
```

**요청 Body:**
```json
{
  "email": "user@example.com",
  "password": "password123",
  "gender": "남",           // 필수: "남" 또는 "여"
  "is_married": true,        // 필수: 결혼 여부
  "region": "서울",          // 필수: 거주 지역 (시/도)
  "age": 30                  // 필수: 나이
}
```

**응답:**
```json
{
  "id": 1,
  "email": "user@example.com",
  "gender": "남",
  "is_married": true,
  "region": "서울",
  "age": 30,
  "profile": {},
  "is_active": true,
  "created_at": "2024-01-01T00:00:00",
  "updated_at": null
}
```

### 2. 추가 프로필 정보 입력 (시뮬레이션용)

```http
PUT /api/users/{user_id}/profile
```

**요청 Body:**
```json
{
  "profile": {
    "occupation": "자영업자",        // 직업
    "monthly_income": 500,           // 월평균 소득 (만원)
    "military_service": "유",        // 군복무: "유", "무", "복무중"
    "dependents": 2,                 // 부양가족 수
    "spouse": {                      // 배우자 정보
      "age": 28,
      "monthly_income": 300
    },
    "children": [                    // 자녀 정보
      {"age": 5},
      {"age": 3}
    ],
    "tax_year": 2024                 // 세무 연도
  }
}
```

**특징:**
- 기존 `profile` 데이터와 **병합**됩니다
- 부분 업데이트 가능 (일부 필드만 업데이트 가능)
- 새 필드 자유롭게 추가 가능

**응답:**
```json
{
  "id": 1,
  "email": "user@example.com",
  "gender": "남",
  "is_married": true,
  "region": "서울",
  "age": 30,
  "profile": {
    "occupation": "자영업자",
    "monthly_income": 500,
    "military_service": "유",
    "dependents": 2,
    "spouse": {"age": 28, "monthly_income": 300},
    "children": [{"age": 5}, {"age": 3}],
    "tax_year": 2024
  },
  "is_active": true,
  "created_at": "2024-01-01T00:00:00",
  "updated_at": "2024-01-02T00:00:00"
}
```

### 3. 사용자 정보 조회

```http
GET /api/users/{user_id}
```

**응답:** 회원가입 응답과 동일

### 4. 기본 프로필 수정

```http
PUT /api/users/{user_id}
```

**요청 Body (모든 필드 선택사항):**
```json
{
  "gender": "여",
  "is_married": false,
  "region": "부산",
  "age": 31
}
```

### 5. 개인 맞춤 시뮬레이션 실행

```http
POST /api/simulations/user/{user_id}/policy/{policy_id}
```

DB에 저장된 사용자 프로필을 자동으로 사용하여 시뮬레이션 실행

## 사용 예시 (Python)

```python
import requests

BASE_URL = "http://localhost:8080/api"

# 1. 회원가입
signup_data = {
    "email": "user@example.com",
    "password": "password123",
    "gender": "남",
    "is_married": True,
    "region": "서울",
    "age": 30
}

response = requests.post(f"{BASE_URL}/users/", json=signup_data)
user = response.json()
user_id = user["id"]

# 2. 추가 프로필 입력 (나중에)
profile_data = {
    "profile": {
        "occupation": "자영업자",
        "monthly_income": 500,
        "military_service": "유",
        "dependents": 2,
        "spouse": {"age": 28, "monthly_income": 300},
        "children": [{"age": 5}, {"age": 3}]
    }
}

response = requests.put(f"{BASE_URL}/users/{user_id}/profile", json=profile_data)

# 3. 시뮬레이션 실행
response = requests.post(f"{BASE_URL}/simulations/user/{user_id}/policy/{policy_id}")
simulation_result = response.json()
```

## 데이터 구조

### 기본 필드 (DB 컬럼)
- `id`: 사용자 ID
- `email`: 이메일 (고유)
- `hashed_password`: 해시된 비밀번호
- `gender`: 성별 ("남", "여")
- `is_married`: 결혼 여부
- `region`: 거주 지역
- `age`: 나이
- `is_active`: 활성 상태
- `created_at`: 생성일시
- `updated_at`: 수정일시

### 가변 데이터 (`profile` JSON)
다음 정보들은 `profile` JSON에 저장되며 자유롭게 추가/수정 가능:
- `occupation`: 직업
- `monthly_income`: 월평균 소득 (만원)
- `military_service`: 군복무 상태
- `dependents`: 부양가족 수
- `spouse`: 배우자 정보
- `children`: 자녀 정보 리스트
- `tax_year`: 세무 연도
- 기타 시뮬레이션에 필요한 모든 데이터

