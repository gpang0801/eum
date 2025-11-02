from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON
from sqlalchemy.sql import func
from app.core.database import Base

class User(Base):
    __tablename__ = "users"

    # 기본 필드
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    
    # 프로필 기본 필드 (자주 사용되는 필드)
    gender = Column(String, nullable=True)  # "남", "여"
    is_married = Column(Boolean, nullable=True)  # 결혼 여부
    region = Column(String, nullable=True)  # 거주 지역 (시/도)
    age = Column(Integer, nullable=True)  # 나이
    
    # 가변적인 데이터는 profile JSON에 저장
    # 예: occupation, monthly_income, military_service, dependents, spouse, children, tax_year 등
    profile = Column(JSON, default={})
    
    # 시스템 필드
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
