from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class Simulation(Base):
    __tablename__ = "simulations"

    id = Column(Integer, primary_key=True, index=True)
    simulation_id = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"))
    policy_id = Column(String, ForeignKey("policies.policy_id"), nullable=False)
    user_profile = Column(JSON)  # 시뮬레이션 시 사용된 사용자 정보
    baseline_result = Column(JSON)
    reform_result = Column(JSON)
    delta = Column(JSON)  # 차이 계산 결과
    visualization_data = Column(JSON)
    explanation = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    user = relationship("User", backref="simulations")
    policy = relationship("Policy", backref="simulations")
