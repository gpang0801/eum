from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.common import User, UserCreate, UserUpdate, UserProfileUpdate
from app.models.user import User as UserModel
from passlib.context import CryptContext
from datetime import datetime
import json

router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password: str) -> str:
    """비밀번호 해싱"""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """비밀번호 검증"""
    return pwd_context.verify(plain_password, hashed_password)

@router.post("/", response_model=User)
async def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """사용자 회원가입
    
    기본 프로필 정보만 입력받습니다:
    - email: 이메일 (필수)
    - password: 비밀번호 (필수)
    - gender: 성별 (필수, "남" 또는 "여")
    - is_married: 결혼 여부 (필수)
    - region: 거주 지역 (필수, 시/도)
    - age: 나이 (필수)
    
    시뮬레이션을 위한 추가 정보(직업, 소득, 자녀 등)는 나중에
    PUT /api/users/{user_id}/profile 엔드포인트로 입력받습니다.
    """
    # 이메일 중복 확인
    existing_user = db.query(UserModel).filter(UserModel.email == user.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="이미 등록된 이메일입니다.")
    
    # 새 사용자 생성 (기본 프로필만)
    db_user = UserModel(
        email=user.email,
        hashed_password=get_password_hash(user.password),
        gender=user.gender,
        is_married=user.is_married,
        region=user.region,
        age=user.age,
        profile=user.profile or {}  # 회원가입 시 추가 정보는 선택사항
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return db_user

@router.get("/{user_id}", response_model=User)
async def get_user(user_id: int, db: Session = Depends(get_db)):
    """사용자 정보 조회"""
    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")
    return user

@router.get("/me", response_model=User)
async def get_current_user(db: Session = Depends(get_db)):
    """현재 사용자 정보 조회"""
    # TODO: JWT 토큰에서 사용자 정보 추출
    # 임시로 첫 번째 사용자 반환
    user = db.query(UserModel).first()
    if not user:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")
    return user

@router.put("/{user_id}", response_model=User)
async def update_user(
    user_id: int,
    user_update: UserUpdate,
    db: Session = Depends(get_db)
):
    """사용자 기본 정보 수정 (나이, 성별, 거주지역, 결혼여부)"""
    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")
    
    # 기본 필드 업데이트
    if user_update.gender is not None:
        user.gender = user_update.gender
    if user_update.is_married is not None:
        user.is_married = user_update.is_married
    if user_update.region is not None:
        user.region = user_update.region
    if user_update.age is not None:
        user.age = user_update.age
    
    # profile 병합 (기존 데이터 + 새 데이터)
    if user_update.profile is not None:
        current_profile = user.profile or {}
        current_profile.update(user_update.profile)
        user.profile = current_profile
    
    # updated_at 자동 업데이트
    user.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(user)
    
    return user

@router.put("/{user_id}/profile", response_model=User)
async def update_user_profile(
    user_id: int,
    profile_update: UserProfileUpdate,
    db: Session = Depends(get_db)
):
    """시뮬레이션을 위한 추가 프로필 정보 입력/수정
    
    회원가입 시 입력하지 않은 추가 정보를 나중에 입력받습니다.
    - occupation: 직업
    - monthly_income: 월평균 소득
    - military_service: 군복무 상태
    - dependents: 부양가족 수
    - spouse: 배우자 정보
    - children: 자녀 정보
    - tax_year: 세무 연도
    등 모든 가변 데이터를 profile JSON에 저장
    
    기존 profile 데이터와 병합되므로 부분 업데이트 가능합니다.
    """
    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")
    
    # profile 병합 (기존 데이터 유지 + 새 데이터 추가)
    current_profile = user.profile or {}
    current_profile.update(profile_update.profile)
    user.profile = current_profile
    
    # updated_at 자동 업데이트
    user.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(user)
    
    return user

@router.patch("/{user_id}/profile", response_model=User)
async def patch_user_profile(
    user_id: int,
    profile_update: UserProfileUpdate,
    db: Session = Depends(get_db)
):
    """시뮬레이션을 위한 추가 프로필 정보 부분 업데이트 (PUT /{user_id}/profile과 동일)"""
    return await update_user_profile(user_id, profile_update, db)

@router.get("/me/simulations")
async def get_my_simulations(db: Session = Depends(get_db)):
    """내 시뮬레이션 이력 조회"""
    # TODO: 사용자별 시뮬레이션 이력 조회
    return []

@router.post("/login")
async def login(email: str, password: str, db: Session = Depends(get_db)):
    """로그인"""
    user = db.query(UserModel).filter(UserModel.email == email).first()
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(status_code=401, detail="이메일 또는 비밀번호가 잘못되었습니다.")
    
    # TODO: JWT 토큰 생성 및 반환
    return {"access_token": "fake_token", "token_type": "bearer", "user_id": user.id}
