from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.common import SimulationInput, SimulationOutput

router = APIRouter()

@router.post("/", response_model=SimulationOutput)
async def run_simulation(
    input_data: SimulationInput,
    db: Session = Depends(get_db)
):
    """
    정책 시뮬레이션 실행
    PolicyEngine을 통해 baseline과 reform 계산 후 차이 반환
    """
    # TODO: PolicyEngine 호출 및 계산 로직
    return {
        "simulation_id": "sim_001",
        "policy_id": input_data.policy_id,
        "baseline_result": {"total_cost": 27500},
        "reform_result": {"total_cost": 24750},
        "delta": {"total_cost": -2750},
        "visualization_data": {},
        "explanation": "월 100kg 사용 시 2,750원 절감"
    }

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
