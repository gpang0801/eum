from pydantic import BaseModel
from typing import Optional
from datetime import datetime, date

# Token Schema
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: Optional[str] = None

# User Schema
class UserBase(BaseModel):
    email: str
    nickname: str

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    nickname: Optional[str] = None
    profile: Optional[dict] = None

class User(UserBase):
    id: int
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True

# Policy Schema
class PolicyBase(BaseModel):
    title: str
    department: str
    announcement_date: date
    comment_deadline: date

class PolicyCreate(PolicyBase):
    content: str
    raw_data: dict

class Policy(PolicyBase):
    id: int
    policy_id: str
    category: str
    subcategory: Optional[str] = None
    summary: Optional[str] = None
    effective_period: Optional[dict] = None
    variables: Optional[dict] = None
    created_at: datetime

    class Config:
        from_attributes = True

# Simulation Schema
class SimulationInput(BaseModel):
    policy_id: str
    user_profile: dict

class SimulationOutput(BaseModel):
    simulation_id: str
    policy_id: str
    baseline_result: dict
    reform_result: dict
    delta: dict
    visualization_data: dict
    explanation: str

class SimulationHistory(SimulationOutput):
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True
