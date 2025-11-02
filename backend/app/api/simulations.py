from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.common import SimulationInput, SimulationOutput
from app.models.user import User as UserModel
from app.services.policy_rag import PolicyRAGSystem, UserProfile, FamilyMember, create_rag_system
from app.models.policy import Policy as PolicyModel
from typing import Optional, List, Dict, Any
import uuid
import json

router = APIRouter()

def convert_user_to_profile(user: UserModel) -> UserProfile:
    """DB User 모델을 RAG UserProfile로 변환"""
    profile_data = user.profile or {}
    
    # FamilyMember 변환
    spouse = None
    if profile_data.get("spouse"):
        spouse = FamilyMember(
            age=profile_data["spouse"].get("age"),
            monthly_income=profile_data["spouse"].get("monthly_income")
        )
    
    children = None
    if profile_data.get("children"):
        children = [
            FamilyMember(
                age=child.get("age"),
                monthly_income=child.get("monthly_income")
            )
            for child in profile_data["children"]
        ]
    
    return UserProfile(
        tax_year=profile_data.get("tax_year"),
        married=user.is_married,
        gender=user.gender,
        military_service=profile_data.get("military_service"),
        dependents=profile_data.get("dependents"),
        region=user.region,
        age=user.age,
        monthly_income=profile_data.get("monthly_income"),
        occupation=profile_data.get("occupation"),
        spouse=spouse,
        children=children
    )

@router.post("/", response_model=SimulationOutput)
async def run_simulation(
    input_data: SimulationInput,
    additional_inputs: Optional[dict] = None,
    db: Session = Depends(get_db),
    rag_system: PolicyRAGSystem = Depends(create_rag_system)
):
    """
    정책 시뮬레이션 실행
    사용자 프로필 기반으로 개인 맞춤 시뮬레이션 실행
    
    Args:
        input_data: 기본 시뮬레이션 입력 (policy_id, user_profile)
        additional_inputs: 정책별 추가 입력 변수 (선택사항)
    """
    # 정책 조회
    policy = db.query(PolicyModel).filter(PolicyModel.policy_id == input_data.policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="정책을 찾을 수 없습니다.")
    
    # 사용자 프로필 변환 (user_profile이 dict로 전달됨)
    # UserProfile 객체 생성
    profile_data = input_data.user_profile
    
    spouse = None
    if profile_data.get("spouse"):
        spouse = FamilyMember(
            age=profile_data["spouse"].get("age"),
            monthly_income=profile_data["spouse"].get("monthly_income")
        )
    
    children = None
    if profile_data.get("children"):
        children = [
            FamilyMember(
                age=child.get("age"),
                monthly_income=child.get("monthly_income")
            )
            for child in profile_data["children"]
        ]
    
    user_profile = UserProfile(
        tax_year=profile_data.get("tax_year"),
        married=profile_data.get("married"),
        gender=profile_data.get("gender"),
        military_service=profile_data.get("military_service"),
        dependents=profile_data.get("dependents"),
        region=profile_data.get("region"),
        age=profile_data.get("age"),
        monthly_income=profile_data.get("monthly_income"),
        occupation=profile_data.get("occupation"),
        spouse=spouse,
        children=children
    )
    
    # 개인 맞춤 분석 생성 (추가 입력 포함)
    if policy.content:
        try:
            # 추가 입력은 query 파라미터나 request body에서 받을 수 있음
            # 여기서는 additional_inputs 파라미터 사용
            analysis = rag_system.generate_personalized_analysis(
                policy_content=policy.content,
                policy_title=policy.title,
                user_profile=user_profile,
                additional_inputs=additional_inputs
            )
            
            return {
                "simulation_id": str(uuid.uuid4()),
                "policy_id": input_data.policy_id,
                "baseline_result": analysis.comparison.get("before", {}),
                "reform_result": analysis.comparison.get("after", {}),
                "delta": analysis.impact_data,
                "visualization_data": {
                    "impact_amount": analysis.impact_data.get("impact_amount", {}),
                    "change_rate": analysis.impact_data.get("change_rate", {}),
                    "breakdown": analysis.impact_data.get("breakdown", []),
                    "comparison": analysis.comparison
                },
                "explanation": analysis.personalized_summary
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"시뮬레이션 실행 중 오류: {str(e)}")
    
    raise HTTPException(status_code=400, detail="정책 본문이 없습니다.")

@router.post("/user/{user_id}/policy/{policy_id}", response_model=SimulationOutput)
async def run_user_simulation(
    user_id: int,
    policy_id: str,
    additional_inputs: Optional[dict] = None,
    db: Session = Depends(get_db),
    rag_system: PolicyRAGSystem = Depends(create_rag_system)
):
    """
    사용자 프로필 기반 개인 맞춤 시뮬레이션 실행
    DB에 저장된 사용자 정보를 자동으로 사용
    
    Args:
        user_id: 사용자 ID
        policy_id: 정책 ID
        additional_inputs: 정책별 추가 입력 변수 (선택사항)
                          예: {"monthly_transport_fee": 50000, "annual_income": 4000}
    """
    # 사용자 조회
    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")
    
    # 정책 조회
    policy = db.query(PolicyModel).filter(PolicyModel.policy_id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="정책을 찾을 수 없습니다.")
    
    # UserProfile로 변환
    user_profile = convert_user_to_profile(user)
    
    # 개인 맞춤 분석 생성 (추가 입력 포함)
    if policy.content:
        try:
            analysis = rag_system.generate_personalized_analysis(
                policy_content=policy.content,
                policy_title=policy.title,
                user_profile=user_profile,
                additional_inputs=additional_inputs
            )
            
            return {
                "simulation_id": str(uuid.uuid4()),
                "policy_id": policy_id,
                "baseline_result": analysis.comparison.get("before", {}),
                "reform_result": analysis.comparison.get("after", {}),
                "delta": analysis.impact_data,
                "visualization_data": {
                    "impact_amount": analysis.impact_data.get("impact_amount", {}),
                    "change_rate": analysis.impact_data.get("change_rate", {}),
                    "breakdown": analysis.impact_data.get("breakdown", []),
                    "comparison": analysis.comparison
                },
                "explanation": analysis.personalized_summary
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"시뮬레이션 실행 중 오류: {str(e)}")
    
    raise HTTPException(status_code=400, detail="정책 본문이 없습니다.")

@router.get("/{simulation_id}", response_model=SimulationOutput)
async def get_simulation(
    simulation_id: str,
    db: Session = Depends(get_db)
):
    """시뮬레이션 결과 조회"""
    # TODO: 시뮬레이션 결과 조회 로직
    raise HTTPException(status_code=404, detail="Simulation not found")

@router.get("/policy/{policy_id}/aggregate")
async def get_aggregate_statistics(
    policy_id: str,
    db: Session = Depends(get_db)
):
    """특정 정책에 대한 집계 통계 (평균 절감액 등)"""
    # TODO: 집계 통계 계산 로직
    return {
        "policy_id": policy_id,
        "average_savings": 0,
        "total_simulations": 0,
        "distribution": []
    }
