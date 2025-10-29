# 프로젝트 구조

## 전체 디렉토리 구조

```
e-eum-civic-tech/
├── backend/                          # FastAPI 백엔드
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                  # FastAPI 앱 진입점
│   │   ├── api/                     # API 엔드포인트
│   │   │   ├── __init__.py
│   │   │   ├── policies.py          # 정책 관련 API
│   │   │   ├── users.py             # 사용자 관련 API
│   │   │   └── simulations.py       # 시뮬레이션 API
│   │   ├── models/                  # 데이터베이스 모델
│   │   │   ├── __init__.py
│   │   │   ├── user.py              # 사용자 모델
│   │   │   ├── policy.py            # 정책 모델
│   │   │   └── simulation.py        # 시뮬레이션 모델
│   │   ├── schemas/                 # Pydantic 스키마
│   │   │   ├── __init__.py
│   │   │   └── common.py            # 공통 스키마
│   │   ├── core/                    # 핵심 설정
│   │   │   ├── __init__.py
│   │   │   ├── config.py            # 환경 설정
│   │   │   └── database.py          # DB 연결
│   │   ├── services/                # 비즈니스 로직
│   │   │   ├── __init__.py
│   │   │   ├── crawler.py           # 입법예고 크롤러
│   │   │   └── llm_analyzer.py      # LLM 분석기
│   │   ├── crawlers/                # 크롤러 유틸
│   │   │   └── __init__.py
│   │   └── policyengine/            # 정책 계산 엔진
│   │       ├── __init__.py
│   │       ├── lpg_tax_extension.py # LPG 세율 계산
│   │       └── health_insurance.py  # 건강보험료 계산
│   ├── requirements.txt             # Python 의존성
│   ├── Dockerfile                   # Docker 이미지
│   └── .env.example                 # 환경 변수 예시
│
├── frontend/                        # React 프론트엔드
│   ├── src/
│   │   ├── components/              # 재사용 컴포넌트
│   │   │   └── Navbar.tsx           # 네비게이션 바
│   │   ├── pages/                   # 페이지 컴포넌트
│   │   │   ├── HomePage.tsx         # 메인 페이지
│   │   │   ├── PolicyListPage.tsx   # 정책 목록
│   │   │   ├── PolicyDetailPage.tsx # 정책 상세
│   │   │   ├── SimulationPage.tsx   # 시뮬레이션
│   │   │   ├── LibraryPage.tsx      # 라이브러리
│   │   │   └── MyPage.tsx           # 마이페이지
│   │   ├── services/                # API 통신
│   │   │   └── api.ts               # API 클라이언트
│   │   ├── index.tsx                # React 진입점
│   │   ├── index.css                # 글로벌 스타일
│   │   └── App.tsx                  # 앱 컴포넌트
│   ├── public/
│   │   └── index.html               # HTML 템플릿
│   ├── package.json                 # Node.js 의존성
│   ├── tsconfig.json                # TypeScript 설정
│   ├── tailwind.config.js           # Tailwind CSS 설정
│   └── Dockerfile                   # Docker 이미지
│
├── docs/                            # 문서
│   └── PROJECT_STRUCTURE.md
│
├── docker-compose.yml               # Docker Compose 설정
├── .gitignore                       # Git 제외 파일
└── README.md                        # 프로젝트 소개

```

## 주요 기능별 파일

### 1. 백엔드 (Backend)

#### API 엔드포인트
- `app/api/policies.py`: 정책 목록 조회, 상세 조회, 투표 기능
- `app/api/users.py`: 사용자 회원가입, 로그인, 프로필 관리
- `app/api/simulations.py`: 시뮬레이션 실행 및 결과 조회

#### 데이터 모델
- `app/models/user.py`: 사용자 정보 (이메일, 닉네임, 프로필 등)
- `app/models/policy.py`: 정책 정보 (제목, 내용, 카테고리 등)
- `app/models/simulation.py`: 시뮬레이션 결과 이력

#### 정책 계산 엔진
- `app/policyengine/lpg_tax_extension.py`: LPG 세율 인하 정책 계산
- `app/policyengine/health_insurance.py`: 건강보험료 조정 계산

#### 서비스
- `app/services/crawler.py`: 입법예고안 크롤링 (moleg.go.kr)
- `app/services/llm_analyzer.py`: LLM을 활용한 정책 분석

### 2. 프론트엔드 (Frontend)

#### 페이지
- `pages/HomePage.tsx`: 메인 페이지 (정책 소개 및 최근 정책 표시)
- `pages/PolicyListPage.tsx`: 입법예고안 목록
- `pages/PolicyDetailPage.tsx`: 정책 상세 정보 및 시뮬레이션 시작
- `pages/SimulationPage.tsx`: 사용자 입력 및 결과 시각화
- `pages/MyPage.tsx`: 개인 활동 기록 및 하트 누른 정책
- `pages/LibraryPage.tsx`: 정책 라이브러리 (카테고리별 분류)

#### 공통 컴포넌트
- `components/Navbar.tsx`: 네비게이션 바

#### 서비스
- `services/api.ts`: 백엔드 API 통신 클라이언트

## 데이터 흐름

1. **정책 크롤링 및 분석**
   - 크롤러가 입법예고안 수집
   - LLM이 정책 변수 추출 (세율 변화 등)
   - DB에 저장

2. **시뮬레이션 실행**
   - 사용자가 프로필 입력
   - PolicyEngine이 baseline과 reform 계산
   - 차이 계산 및 자연어 설명 생성
   - 결과 시각화 및 반환

3. **사용자 피드백**
   - 투표 (찬성/반대)
   - 하트 누르기
   - 시뮬레이션 이력 조회

## 주요 기술 스택

### Backend
- **FastAPI**: 비동기 웹 프레임워크
- **SQLAlchemy**: ORM
- **Pydantic**: 데이터 검증
- **OpenAI API**: LLM 분석

### Frontend
- **React 18**: UI 라이브러리
- **TypeScript**: 타입 안정성
- **Tailwind CSS**: 스타일링
- **Recharts**: 데이터 시각화
- **React Router**: 라우팅

### DevOps
- **Docker**: 컨테이너화
- **PostgreSQL**: 데이터베이스
- **Redis**: 캐싱 (선택사항)

## 실행 방법

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm start
```

### Docker Compose
```bash
docker-compose up -d
```

## 개발 일정

- **10/29 ~ 10/30**: 기획 및 설계
- **10/31 ~ 11/4**: 백엔드 개발
- **11/1 ~ 11/5**: 프론트엔드 개발
- **11/6 ~ 11/9**: 통합 및 테스트
- **11/10 ~ 11/12**: 최적화 및 리포트
- **11/13 ~ 11/14**: 중간 보고
