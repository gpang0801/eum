# 간단한 서버 실행 가이드

## 포트 변경해서 실행하기

### 방법 1: 포트 지정
```bash
cd backend
python3 -m uvicorn app.main:app --reload --port 8001
```

### 방법 2: 사용 가능한 포트 자동 찾기
```bash
# 8000 포트 확인
lsof -ti:8000 && PORT=8001 || PORT=8000

# 해당 포트로 실행
python3 -m uvicorn app.main:app --reload --port $PORT
```

### 방법 3: 스크립트 사용
```bash
cd backend
./start_server.sh 8001
```

## 다양한 포트 옵션

- `--port 8000` (기본)
- `--port 8001`
- `--port 8080`
- `--port 3000`
- 원하는 포트 번호로 변경 가능!

## 주의사항

포트를 변경하면 브라우저에서 접속할 때도 포트를 변경해야 합니다:
- http://localhost:8001/docs (8001 포트 사용 시)
- http://localhost:8080/docs (8080 포트 사용 시)

