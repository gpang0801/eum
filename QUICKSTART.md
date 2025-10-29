# 빠른 시작 가이드

## 프로젝트 구조

```
e-eum-civic-tech/
├── backend/          # FastAPI 백엔드
├── frontend/         # React 프론트엔드
├── docs/            # 문서
└── docker-compose.yml
```

## 개발 환경 설정

### 1. 백엔드 실행

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

백엔드가 `http://localhost:8000`에서 실행됩니다.

### 2. 프론트엔드 실행

```bash
cd frontend
npm install
npm start
```

프론트엔드가 `http://localhost:3000`에서 실행됩니다.

### 3. Docker Compose로 전체 실행

```bash
docker-compose up -d
```

## 주요 기능

1. **입법예고 목록**: `/policies`
2. **정책 상세**: `/policies/{policyId}`
3. **시뮬레이션**: `/simulate/{policyId}`
4. **마이페이지**: `/mypage`
5. **라이브러리**: `/library`

## API 문서

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 환경 변수 설정

`backend/.env` 파일을 생성하고 다음 변수를 설정하세요:

```env
DATABASE_URL=postgresql://user:password@localhost/eum_db
OPENAI_API_KEY=your_api_key
SECRET_KEY=your_secret_key
```

## 다음 단계

1. 데이터베이스 마이그레이션 실행
2. 크롤러 실행하여 입법예고안 수집
3. 정책 시뮬레이션 테스트
