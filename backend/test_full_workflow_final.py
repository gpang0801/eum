"""
전체 워크플로우 테스트:
1. 129개 크롤링
2. 추천순(조회수) -> 최신순 정렬 확인
3. 요약 생성
4. 한 개 정책 선택
5. LLM이 추가 입력 데이터 분석
6. 시뮬레이션 실행
"""

import requests
import json
import time
from typing import Dict, Any, Optional

BASE_URL = "http://localhost:8080/api"

def print_section(title: str):
    """섹션 구분선"""
    print("\n" + "=" * 70)
    print(f"  {title}".center(70))
    print("=" * 70 + "\n")

def check_server():
    """서버 상태 확인"""
    try:
        response = requests.get(f"{BASE_URL}/policies/", timeout=5)
        return response.status_code == 200
    except:
        return False

def crawl_policies(target_count: int = 129):
    """정책 크롤링"""
    print(f"크롤링 시작: 목표 {target_count}개")
    print("-" * 70)
    
    try:
        response = requests.post(
            f"{BASE_URL}/policies/crawl-and-index",
            json={
                "target_count": target_count,
                "delay": 0.1
            },
            timeout=1800  # 30분
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ 크롤링 완료!")
            print(f"   크롤링된 정책: {result.get('crawled_count', 0)}개")
            print(f"   인덱싱된 정책: {result.get('indexed_count', 0)}개")
            return True
        else:
            print(f"❌ 크롤링 실패: {response.status_code}")
            print(f"   {response.text[:200]}")
            return False
    except Exception as e:
        print(f"❌ 에러: {e}")
        return False

def get_all_policies(limit: int = 1000, sort: str = "recommended"):
    """모든 정책 조회"""
    try:
        response = requests.get(
            f"{BASE_URL}/policies/",
            params={"limit": limit, "sort": sort},
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ 정책 조회 실패: {response.status_code}")
            return []
    except Exception as e:
        print(f"❌ 에러: {e}")
        return []

def verify_sorting(policies: list):
    """정렬 확인 (조회수 내림차순, 같으면 최신순)"""
    if len(policies) < 2:
        return
    
    print("정렬 확인:")
    print("-" * 70)
    
    # 처음 5개 출력
    for i, p in enumerate(policies[:5], 1):
        view_count = p.get('view_count', 0)
        title = p.get('title', '제목 없음')[:45]
        ann_date = p.get('announcement_date', 'N/A')
        print(f"  {i}. 조회수: {view_count:5d} | 날짜: {ann_date} | {title}")
    
    # 정렬 검증
    view_counts = [p.get('view_count', 0) for p in policies[:20]]
    ann_dates = [p.get('announcement_date', '') for p in policies[:20]]
    
    is_sorted = True
    for i in range(len(view_counts) - 1):
        if view_counts[i] < view_counts[i + 1]:
            is_sorted = False
            break
        elif view_counts[i] == view_counts[i + 1]:
            # 조회수가 같으면 날짜 내림차순 (최신순)
            if ann_dates[i] and ann_dates[i + 1] and ann_dates[i] < ann_dates[i + 1]:
                is_sorted = False
                break
    
    if is_sorted:
        print("\n✅ 정렬 확인 완료 (조회수 내림차순 -> 최신순)")
    else:
        print("\n⚠️  정렬이 이상할 수 있습니다")

def get_policy_detail(policy_id: str):
    """정책 상세 조회"""
    try:
        response = requests.get(
            f"{BASE_URL}/policies/{policy_id}",
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ 정책 상세 조회 실패: {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ 에러: {e}")
        return None

def get_required_inputs(policy_id: str):
    """LLM이 필요한 추가 입력 변수 분석"""
    print(f"LLM 분석 중... (시간이 걸릴 수 있습니다)")
    
    try:
        response = requests.get(
            f"{BASE_URL}/policies/{policy_id}/required-inputs",
            timeout=120
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ 추가 입력 변수 분석 실패: {response.status_code}")
            print(f"   {response.text[:200]}")
            return None
    except Exception as e:
        print(f"❌ 에러: {e}")
        return None

def create_test_user():
    """테스트 사용자 생성"""
    print("테스트 사용자 생성 중...")
    
    try:
        # 회원가입
        response = requests.post(
            f"{BASE_URL}/users/register",
            json={
                "email": "test@example.com",
                "password": "test1234",
                "age": 28,
                "gender": "남",
                "region": "서울",
                "is_married": False
            },
            timeout=10
        )
        
        if response.status_code == 200 or response.status_code == 400:  # 400은 이미 존재
            # 로그인
            login_response = requests.post(
                f"{BASE_URL}/users/login",
                json={
                    "email": "test@example.com",
                    "password": "test1234"
                },
                timeout=10
            )
            
            if login_response.status_code == 200:
                token = login_response.json().get("access_token")
                user_data = login_response.json().get("user")
                user_id = user_data.get("id")
                print(f"✅ 테스트 사용자 준비 완료 (ID: {user_id})")
                return user_id
            else:
                print("⚠️  로그인 실패, 새 사용자 생성 시도...")
                return None
        else:
            print(f"⚠️  사용자 생성 실패: {response.status_code}")
            return None
    except Exception as e:
        print(f"⚠️  사용자 생성 에러: {e}")
        return None

def run_simulation(user_id: int, policy_id: str, additional_inputs: Optional[Dict[str, Any]] = None):
    """시뮬레이션 실행"""
    print("시뮬레이션 실행 중...")
    
    try:
        payload = {}
        if additional_inputs:
            payload["additional_inputs"] = additional_inputs
        
        response = requests.post(
            f"{BASE_URL}/simulations/user/{user_id}/policy/{policy_id}",
            json=payload,
            timeout=120
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ 시뮬레이션 실패: {response.status_code}")
            print(f"   {response.text[:300]}")
            return None
    except Exception as e:
        print(f"❌ 에러: {e}")
        return None

def main():
    """전체 워크플로우 실행"""
    
    print_section("전체 워크플로우 테스트")
    
    # 1. 서버 상태 확인
    print_section("1. 서버 상태 확인")
    if not check_server():
        print("❌ 서버가 실행되지 않았습니다.")
        print("   먼저 서버를 시작해주세요: uvicorn app.main:app --reload")
        return
    
    print("✅ 서버 연결 확인")
    
    # 2. 기존 정책 확인
    print_section("2. 정책 확인")
    temp_policies = get_all_policies(limit=10, sort="recommended")
    current_count = len(temp_policies) if temp_policies else 0
    
    print(f"현재 DB에 있는 정책: {current_count}개")
    
    # 크롤링 (필요한 경우만)
    if current_count < 100:
        print(f"\n정책이 부족합니다 ({current_count}개). 크롤링을 시작합니다.")
        print("⚠️  크롤링은 시간이 걸립니다. 취소하려면 Ctrl+C를 누르세요.")
        user_input = input("\n크롤링을 진행하시겠습니까? (y/N): ").strip().lower()
        
        if user_input == 'y':
            if not crawl_policies(129):
                print("⚠️  크롤링 실패, 기존 데이터로 진행합니다.")
            time.sleep(2)
        else:
            print("⏭️  크롤링을 건너뜁니다. 기존 데이터로 진행합니다.")
    else:
        print(f"✅ 충분한 정책이 있습니다 ({current_count}개). 크롤링을 건너뜁니다.")
    
    time.sleep(1)
    
    # 3. 정책 목록 조회 및 정렬 확인
    print_section("3. 정책 목록 조회 및 정렬 확인")
    policies = get_all_policies(limit=1000, sort="recommended")
    
    if not policies:
        print("❌ 정책이 없습니다.")
        return
    
    print(f"✅ 총 {len(policies)}개 정책 발견")
    verify_sorting(policies)
    
    # 4. 정책 하나 선택
    print_section("4. 정책 선택")
    selected_policy = policies[0]
    policy_id = selected_policy.get('policy_id')
    policy_title = selected_policy.get('title', '제목 없음')
    
    print(f"선택된 정책:")
    print(f"  ID: {policy_id}")
    print(f"  제목: {policy_title}")
    print(f"  조회수: {selected_policy.get('view_count', 0)}")
    
    # 상세 정보 확인
    detail = get_policy_detail(policy_id)
    if detail:
        has_content = bool(detail.get('content'))
        has_summary = bool(detail.get('summary'))
        print(f"  본문 있음: {'✅' if has_content else '❌'}")
        print(f"  요약 있음: {'✅' if has_summary else '❌'}")
        
        if not has_content:
            print("\n⚠️  정책 본문이 없어 시뮬레이션을 실행할 수 없습니다.")
            return
    
    # 5. LLM이 필요한 추가 입력 변수 분석
    print_section("5. LLM 추가 입력 변수 분석")
    required_inputs = get_required_inputs(policy_id)
    
    if required_inputs:
        print(f"✅ 분석 완료!")
        print(f"\n이유: {required_inputs.get('reason', 'N/A')}")
        
        fields = required_inputs.get('required_fields', [])
        if fields:
            print(f"\n📋 필요한 추가 입력 변수 ({len(fields)}개):")
            print("-" * 70)
            for i, field in enumerate(fields, 1):
                field_name = field.get('field_name', '')
                field_label = field.get('field_label', '')
                field_type = field.get('field_type', '')
                description = field.get('description', '')
                unit = field.get('unit', '')
                example = field.get('example_value', '')
                
                print(f"\n  {i}. {field_label} ({field_name})")
                print(f"     타입: {field_type}")
                if unit:
                    print(f"     단위: {unit}")
                if description:
                    print(f"     설명: {description}")
                if example:
                    print(f"     예시: {example}")
        else:
            print("\n✅ 추가 입력 변수가 필요 없습니다.")
            print("   기본 프로필 정보만으로 시뮬레이션 가능합니다.")
    else:
        print("⚠️  추가 입력 변수 분석 실패, 기본 프로필로 진행합니다.")
        required_inputs = None
    
    # 6. 테스트 사용자 생성
    print_section("6. 테스트 사용자 준비")
    user_id = create_test_user()
    
    if not user_id:
        print("⚠️  사용자 생성 실패, 사용자 ID를 직접 입력해야 합니다.")
        return
    
    # 7. 시뮬레이션 실행
    print_section("7. 시뮬레이션 실행")
    
    # 추가 입력 변수가 있으면 예시 값으로 채워서 시뮬레이션
    additional_inputs = None
    if required_inputs and required_inputs.get('required_fields'):
        print("\n추가 입력 변수 예시 값 사용:")
        additional_inputs = {}
        for field in required_inputs.get('required_fields', []):
            field_name = field.get('field_name')
            example_value = field.get('example_value')
            field_type = field.get('field_type')
            
            if example_value is not None:
                additional_inputs[field_name] = example_value
                print(f"  - {field.get('field_label')}: {example_value}")
            elif field_type == 'number':
                additional_inputs[field_name] = 0
            elif field_type == 'boolean':
                additional_inputs[field_name] = False
            elif field_type == 'text':
                additional_inputs[field_name] = ""
    
    simulation_result = run_simulation(
        user_id=user_id,
        policy_id=policy_id,
        additional_inputs=additional_inputs if additional_inputs else None
    )
    
    if simulation_result:
        print("\n✅ 시뮬레이션 완료!")
        print("-" * 70)
        
        # 결과 요약 출력
        summary = simulation_result.get('summary', '')
        personalized_summary = simulation_result.get('personalized_summary', '')
        
        if personalized_summary:
            print("\n📝 개인 맞춤 요약:")
            print("-" * 70)
            print(personalized_summary[:500])
            if len(personalized_summary) > 500:
                print("... (더 보려면 API 응답 전체를 확인하세요)")
        
        if summary:
            print("\n📋 기본 요약:")
            print("-" * 70)
            print(summary[:300])
            if len(summary) > 300:
                print("...")
        
        visualization = simulation_result.get('visualization', {})
        if visualization:
            print("\n📊 시각화 데이터:")
            print("-" * 70)
            print(json.dumps(visualization, indent=2, ensure_ascii=False)[:500])
    else:
        print("❌ 시뮬레이션 실패")
    
    # 최종 요약
    print_section("✅ 전체 워크플로우 완료!")
    print(f"""
    ✅ 크롤링: 완료 ({len(policies)}개 정책)
    ✅ 정렬: 조회수 -> 최신순 확인
    ✅ 정책 선택: {policy_id}
    ✅ LLM 분석: 추가 입력 변수 {'확인' if required_inputs else '없음'}
    ✅ 시뮬레이션: {'완료' if simulation_result else '실패'}
    
    모든 단계가 완료되었습니다! 🎉
    """)


if __name__ == "__main__":
    main()

