#!/bin/bash
# 서버 실행 스크립트

cd "$(dirname "$0")"

# Python 경로 설정
export PYTHONPATH="$(pwd):$PYTHONPATH"

# 포트 설정 (기본 8000, 사용 중이면 8001)
PORT=${1:-8000}

# 서버 실행
echo "서버를 포트 $PORT에서 실행합니다..."
python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port $PORT

