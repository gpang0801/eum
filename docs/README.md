# 입법예고안 시뮬레이션 플랫폼 문서

## 프로젝트 개요

국민이 입법예고안을 이해하고, 본인에게 미치는 영향을 직접 시뮬레이션해볼 수 있는 Civic Tech 플랫폼입니다.

## 주요 기능

### 1. 입법예고안 크롤링 및 자동 분석
- moleg.go.kr에서 입법예고안 자동 수집
- LLM을 활용한 정책 변수 추출
- 세율, 보험료율 등 정량적 데이터 구조화

### 2. 개인 맞춤 정책 시뮬레이션
- 사용자 프로필 입력 (소득, 가족 구성, 거주지 등)
- PolicyEngine 기반 정책 영향 계산
- Baseline vs Reform 비교 분석

### 3. 결과 시각화 및 비교
- 개인 영향 그래프
- 집단 평균 비교
- 자연어 설명 생성

### 4. 투표 및 피드백
- 정책 찬성/반대 투표
- 하트 누르기
- 댓글 작성

### 5. 정책 라이브러리
- 카테고리별 분류
- 검색 기능
- 과거 정책 이력

## 기술 스택

### Backend
- **FastAPI**: 비동기 웹 프레임워크
- **SQLAlchemy**: ORM
- **PostgreSQL**: 관계형 데이터베이스
- **PolicyEngine**: 정책 계산 엔진
- **OpenAI API**: LLM 분석

### Frontend
- **React 18**: UI 라이브러리
- **TypeScript**: 타입 안정성
- **Tailwind CSS**: 스타일링
- **Recharts**: 데이터 시각화
- **React Router**: 라우팅

## API 명세

### 정책 API
- `GET /api/policies/`: 정책 목록 조회
- `GET /api/policies/{policy_id}`: 정책 상세 조회
- `POST /api/policies/{policy_id}/vote`: 투표

### 시뮬레이션 API
- `POST /api/simulations/`: 시뮬레이션 실행
- `GET /api/simulations/{simulation_id}`: 결과 조회

### 사용자 API
- `POST /api/users/`: 회원가입
- `GET /api/users/me`: 내 정보 조회
- `POST /api/login`: 로그인

## 데이터베이스 스키마

### users
- id: 기본키
- email: 이메일
- nickname: 닉네임
- profile: 프로필 정보 (JSON)

### policies
- id: 기본키
- policy_id: 정책 고유 ID
- title: 제목
- department: 부서
- category: 카테고리
- content: 내용

### simulations
- id: 기본키
- user_id: 사용자 ID
- policy_id: 정책 ID
- baseline_result: 현행 정책 결과
- reform_result: 개정안 결과
- delta: 차이

## 실행 방법

자세한 내용은 `../README.md` 참고
