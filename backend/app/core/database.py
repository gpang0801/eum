from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
import os

# DATABASE_URL 설정 확인
database_url = settings.DATABASE_URL

# SQLite 사용 시 connect_args 추가
connect_args = {}
if database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}  # SQLite는 멀티스레드에서 이 옵션 필요

try:
    engine = create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)
except Exception as e:
    print(f"⚠ 데이터베이스 연결 경고: {e}")
    print("⚠ DATABASE_URL을 확인하세요. API는 일부 기능만 작동할 수 있습니다.")
    engine = create_engine(database_url, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
