# 입법예고안 시뮬레이션 플랫폼

## 프로젝트 개요
국민이 입법예고안을 이해하고, 본인에게 미치는 영향을 직접 시뮬레이션해볼 수 있는 Civic Tech 플랫폼

## 주요 기능
- 🏛️ 입법예고안 크롤링 및 자동 분석
- 📊 개인 맞춤 정책 시뮬레이션
- 📈 결과 시각화 및 비교
- 💬 투표 및 피드백
- 📚 정책 라이브러리

## 기술 스택

### Backend
- FastAPI
- SQLAlchemy
- PolicyEngine-KR (정책 계산 엔진)
- LLM API (GPT-4/Claude)

### Frontend
- React 18
- TypeScript
- Tailwind CSS
- Recharts

## 프로젝트 구조

```
e-eum-civic-tech/
├── backend/               # FastAPI 백엔드
│   ├── app/
│   │   ├── api/          # API 엔드포인트
│   │   ├── models/       # 데이터베이스 모델
│   │   ├── services/     # 비즈니스 로직
│   │   ├── crawlers/     # 입법예고 크롤러
│   │   └── policyengine/ # 정책 계산 엔진
│   └── requirements.txt
├── frontend/             # React 프론트엔드
│   ├── src/
│   │   ├── components/   # 재사용 컴포넌트
│   │   ├── pages/        # 페이지 컴포넌트
│   │   ├── services/     # API 통신
│   │   └── hooks/        # 커스텀 훅
│   └── package.json
├── docs/                 # 문서
└── docker-compose.yml
```

## 설치 및 실행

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

## API 문서
Backend 실행 후: http://localhost:8000/docs

## 개발 일정
- 10/29 ~ 11/9: 핵심 기능 개발
- 11/10 ~ 11/12: 통합 및 테스트
- 11/13 ~ 11/14: 중간 보고
