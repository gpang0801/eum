"""
국민건강보험법 - 보험료율 조정 (2026)
직장가입자, 지역가입자 보험료 계산
"""
from typing import Dict

def calculate_employee_insurance(
    total_pay: float,  # 보수월액 (급여총액)
    baseline_rate: float = 0.0709,
    reform_rate: float = 0.0719
) -> Dict:
    """
    직장가입자 건강보험료 계산
    
    Args:
        total_pay: 급여총액 (원)
        baseline_rate: 현행 보험료율 (2025)
        reform_rate: 개정 보험료율 (2026)
    
    Returns:
        계산 결과
    """
    baseline_premium = int(total_pay * baseline_rate)
    reform_premium = int(total_pay * reform_rate)
    
    return {
        "baseline_premium": baseline_premium,
        "reform_premium": reform_premium,
        "delta": reform_premium - baseline_premium,
        "monthly_delta": reform_premium - baseline_premium,
        "annual_delta": (reform_premium - baseline_premium) * 12
    }

def calculate_local_insurance(
    property_score: int,  # 재산보험료부과점수
    baseline_rate: float = 208.4,
    reform_rate: float = 211.5
) -> Dict:
    """
    지역가입자 건강보험료 계산
    
    Args:
        property_score: 재산보험료부과점수
        baseline_rate: 현행 점수당 금액
        reform_rate: 개정 점수당 금액
    """
    baseline_premium = int(property_score * baseline_rate)
    reform_premium = int(property_score * reform_rate)
    
    return {
        "baseline_premium": baseline_premium,
        "reform_premium": reform_premium,
        "delta": reform_premium - baseline_premium,
        "monthly_delta": reform_premium - baseline_premium,
        "annual_delta": (reform_premium - baseline_premium) * 12
    }
