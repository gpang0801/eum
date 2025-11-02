# 서버 실행 가이드

## 문제 해결

### 1. 포트가 이미 사용 중인 경우
```bash
# 8000 포트를 사용하는 프로세스 종료
lsof -ti:8000 | xargs kill -9

# 또는
ps aux | grep uvicorn | grep -v grep | awk '{print $2}' | xargs kill
```

### 2. 모듈을 찾을 수 없는 경우

**방법 1: 스크립트 사용 (권장)**
```bash
cd backend
./start_server.sh
```

**방법 2: PYTHONPATH 설정**
```bash
cd backend
export PYTHONPATH=$(pwd):$PYTHONPATH
uvicorn app.main:app --reload
```

**방법 3: python -m 사용**
```bash
cd backend
python3 -m uvicorn app.main:app --reload
```

## 간단한 실행 방법

터미널에서:

```bash
cd /Users/jiseong/e-eum-civic-tech/backend
python3 -m uvicorn app.main:app --reload
```

또는

```bash
cd /Users/jiseong/e-eum-civic-tech/backend
./start_server.sh
```

## 서버 확인

서버가 실행되면:
- http://localhost:8000/docs 접속
- 또는 http://localhost:8000/health 로 상태 확인

