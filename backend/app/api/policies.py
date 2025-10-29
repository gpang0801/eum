from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.schemas.common import Policy, PolicyCreate

router = APIRouter()

@router.get("/", response_model=List[Policy])
async def get_policies(
    category: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """
    입법예고안 목록 조회
    카테고리별 필터링, 페이지네이션 지원
    """
    # TODO: 실제 DB 쿼리 구현
    return []

@router.get("/{policy_id}", response_model=Policy)
async def get_policy(policy_id: str, db: Session = Depends(get_db)):
    """특정 정책 상세 조회"""
    # TODO: 실제 DB 쿼리 구현
    raise HTTPException(status_code=404, detail="Policy not found")

@router.post("/", response_model=Policy)
async def create_policy(policy: PolicyCreate, db: Session = Depends(get_db)):
    """새로운 정책 데이터 생성 (크롤러에서 사용)"""
    # TODO: 실제 DB 저장 구현
    pass

@router.post("/{policy_id}/vote")
async def vote_policy(
    policy_id: str,
    vote: str,  # "support", "oppose"
    db: Session = Depends(get_db)
):
    """정책 투표 (찬성/반대)"""
    # TODO: 투표 로직 구현
    return {"message": "Vote recorded", "policy_id": policy_id, "vote": vote}

@router.get("/{policy_id}/statistics")
async def get_policy_statistics(policy_id: str, db: Session = Depends(get_db)):
    """정책 통계 (투표 현황, 시뮬레이션 실행 횟수 등)"""
    # TODO: 통계 조회 로직 구현
    return {
        "policy_id": policy_id,
        "support_count": 0,
        "oppose_count": 0,
        "simulation_count": 0
    }
