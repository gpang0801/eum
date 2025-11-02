from pydantic import BaseModel
from typing import Optional, Dict, Any, List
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

class UserCreate(UserBase):
    """회원가입 시 기본 프로필만 필수"""
    password: str
    # 기본 프로필 필드 (회원가입 시 필수)
    gender: str  # "남", "여"
    is_married: bool  # 결혼 여부
    region: str  # 거주 지역 (시/도)
    age: int  # 나이
    # profile은 회원가입 시 선택사항 (시뮬레이션용 추가 정보는 나중에 입력)
    profile: Optional[dict] = None

class UserUpdate(BaseModel):
    """사용자 정보 수정 - 기본 필드와 profile 모두 업데이트 가능"""
    email: Optional[str] = None
    gender: Optional[str] = None
    is_married: Optional[bool] = None
    region: Optional[str] = None
    age: Optional[int] = None
    profile: Optional[dict] = None  # 가변 데이터 (병합됨)

class UserProfileUpdate(BaseModel):
    """시뮬레이션을 위한 추가 프로필 정보 입력
    
    회원가입 후 나중에 입력받는 정보:
    - occupation: 직업
    - monthly_income: 월평균 소득 (만원)
    - military_service: 군복무 상태
    - dependents: 부양가족 수
    - spouse: 배우자 정보
    - children: 자녀 정보
    - tax_year: 세무 연도
    등 모든 가변 데이터
    """
    profile: dict  # 시뮬레이션용 추가 정보 (기존 profile과 병합됨)

class User(UserBase):
    id: int
    gender: Optional[str] = None
    is_married: Optional[bool] = None
    region: Optional[str] = None
    age: Optional[int] = None
    profile: Optional[dict] = None
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

# Policy Schema
class PolicyBase(BaseModel):
    title: str
    department: str
    announcement_date: date
    comment_deadline: Optional[date] = None  # 크롤링 시 없을 수 있음

class PolicyCreate(PolicyBase):
    policy_id: str
    category: str = "기타"
    content: Optional[str] = None
    raw_data: Optional[dict] = None

class Policy(PolicyBase):
    id: int
    policy_id: str
    category: str
    subcategory: Optional[str] = None
    content: Optional[str] = None  # 본문
    summary: Optional[str] = None
    effective_period: Optional[dict] = None
    variables: Optional[dict] = None
    support_count: int = 0
    oppose_count: int = 0
    view_count: int = 0  # 조회수
    created_at: datetime

    class Config:
        from_attributes = True

# Simulation Schema
class SimulationInput(BaseModel):
    """정책 시뮬레이션 입력 (기존)"""
    policy_id: str
    user_profile: dict

class SimulationWithInputs(BaseModel):
    """정책 시뮬레이션 입력 (추가 입력 포함)"""
    policy_id: str
    user_profile: dict
    additional_inputs: Optional[dict] = None  # 정책별 추가 입력 변수

class SimulationOutput(BaseModel):
    simulation_id: str
    policy_id: str
    baseline_result: dict
    reform_result: dict
    delta: dict
    visualization_data: dict
    explanation: str

class RequiredInputsResponse(BaseModel):
    """정책별 필요한 입력 변수 응답"""
    policy_id: str
    requires_additional_inputs: bool  # 추가 입력이 필요한지 여부
    required_fields: List[Dict[str, Any]]  # RequiredInputField 리스트 (필요한 경우)
    reason: str  # 추가 입력이 필요하지 않은 이유 또는 필요한 이유
    message: str  # UI에 표시할 메시지 (reason 또는 안내 메시지)

class SimulationHistory(SimulationOutput):
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True
