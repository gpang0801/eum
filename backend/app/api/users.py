from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.common import User, UserCreate, UserUpdate

router = APIRouter()

@router.post("/", response_model=User)
async def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """사용자 회원가입"""
    # TODO: 실제 회원가입 로직 구현
    pass

@router.get("/me", response_model=User)
async def get_current_user(db: Session = Depends(get_db)):
    """현재 사용자 정보 조회"""
    # TODO: JWT 토큰에서 사용자 정보 추출
    pass

@router.put("/me", response_model=User)
async def update_user(
    user_update: UserUpdate,
    db: Session = Depends(get_db)
):
    """사용자 정보 수정"""
    # TODO: 사용자 정보 수정 로직
    pass

@router.get("/me/simulations")
async def get_my_simulations(db: Session = Depends(get_db)):
    """내 시뮬레이션 이력 조회"""
    # TODO: 사용자별 시뮬레이션 이력 조회
    return []

@router.post("/login")
async def login(email: str, password: str, db: Session = Depends(get_db)):
    """로그인"""
    # TODO: JWT 토큰 생성 및 반환
    return {"access_token": "fake_token", "token_type": "bearer"}
