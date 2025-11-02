from sqlalchemy import Column, Integer, String, Date, DateTime, JSON, Text
from sqlalchemy.sql import func
from app.core.database import Base

class Policy(Base):
    __tablename__ = "policies"

    id = Column(Integer, primary_key=True, index=True)
    policy_id = Column(String, unique=True, index=True, nullable=False)
    title = Column(String, nullable=False)
    department = Column(String, nullable=False)
    category = Column(String, nullable=False)  # 세금, 복지, 교통 등
    subcategory = Column(String)
    announcement_date = Column(Date, nullable=False)
    comment_deadline = Column(Date, nullable=True)  # 선택사항
    content = Column(Text)
    summary = Column(Text)
    effective_period = Column(JSON)  # {"start": "2025-11-01", "end": "2025-12-31"}
    variables = Column(JSON)  # 추출된 정책 변수 (세율 변화 등)
    raw_data = Column(JSON)  # 원본 크롤링 데이터
    support_count = Column(Integer, default=0)
    oppose_count = Column(Integer, default=0)
    view_count = Column(Integer, default=0)  # 조회수
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
