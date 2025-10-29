"""
개별소비세법 - LPG 부탄 탄력세율 인하 연장 (2025)
PolicyEngine 스타일로 정책 계산 구현
"""
from typing import Dict

def calculate_lpg_tax(
    usage_kg: float,
    month: int = 11,  # 11월 또는 12월
    baseline_rate: float = 275.0,
    reform_rate: float = 247.5
) -> Dict:
    """
    LPG 부탄 개별소비세 계산
    
    Args:
        usage_kg: 월간 LPG 사용량 (kg)
        month: 적용 월 (11 또는 12)
        baseline_rate: 현행 세율 (원/kg)
        reform_rate: 개정 세율 (원/kg)
    
    Returns:
        계산 결과 딕셔너리
    """
    
    # Baseline 계산 (현행 정책)
    baseline_tax = usage_kg * baseline_rate
    
    # Reform 계산 (개정안)
    if month in [11, 12]:  # 2025년 11월~12월만 적용
        reform_tax = usage_kg * reform_rate
    else:
        reform_tax = baseline_tax
    
    # 차이 계산
    delta = reform_tax - baseline_tax
    
    return {
        "usage_kg": usage_kg,
        "baseline_tax": baseline_tax,
        "reform_tax": reform_tax,
        "delta": delta,
        "percentage_saving": (delta / baseline_tax * 100) if baseline_tax > 0 else 0
    }

def run_simulation(user_profile: Dict) -> Dict:
    """
    사용자 프로필 기반 시뮬레이션 실행
    
    Args:
        user_profile: {
            "lpg_usage_kg": 100,  # 월간 사용량
            "user_type": "vehicle"  # vehicle 또는 household
        }
    """
    usage_kg = user_profile.get("lpg_usage_kg", 0)
    
    # 11월, 12월 각각 계산
    nov_result = calculate_lpg_tax(usage_kg, month=11)
    dec_result = calculate_lpg_tax(usage_kg, month=12)
    
    total_saving = nov_result["delta"] + dec_result["delta"]
    
    return {
        "baseline_result": {
            "november": nov_result["baseline_tax"],
            "december": dec_result["baseline_tax"],
            "total": nov_result["baseline_tax"] + dec_result["baseline_tax"]
        },
        "reform_result": {
            "november": nov_result["reform_tax"],
            "december": dec_result["reform_tax"],
            "total": nov_result["reform_tax"] + dec_result["reform_tax"]
        },
        "delta": {
            "november": nov_result["delta"],
            "december": dec_result["delta"],
            "total": total_saving
        },
        "visualization_data": {
            "monthly_comparison": [
                {"month": "11월", "baseline": nov_result["baseline_tax"], "reform": nov_result["reform_tax"]},
                {"month": "12월", "baseline": dec_result["baseline_tax"], "reform": dec_result["reform_tax"]}
            ]
        }
    }
