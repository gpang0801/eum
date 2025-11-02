"""
추가 입력이 필요한 정책으로 시뮬레이션 테스트
1. 정책 목록 조회
2. 정책 하나 선택
3. LLM이 추가 입력 필요 여부 확인
4. 추가 입력이 필요한 정책 찾기
5. 테스트 사용자 생성
6. 추가 입력 변수 입력
7. 시뮬레이션 실행
"""

import requests
import json
import time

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

def get_policies(limit: int = 50):
    """정책 목록 조회"""
    try:
        response = requests.get(
            f"{BASE_URL}/policies/",
            params={"limit": limit, "sort": "recommended"},
            timeout=30
        )
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        print(f"❌ 에러: {e}")
        return []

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
            return None
    except Exception as e:
        print(f"❌ 에러: {e}")
        return None

def create_test_user():
    """테스트 사용자 생성"""
    print("테스트 사용자 생성 중...")
    
    try:
        # 회원가입 시도
        response = requests.post(
            f"{BASE_URL}/users/",
            json={
                "email": "test_simulation@example.com",
                "password": "test1234",
                "age": 28,
                "gender": "남",
                "region": "서울",
                "is_married": False
            },
            timeout=10
        )
        
        if response.status_code == 200:
            user_data = response.json()
            user_id = user_data.get("id")
            print(f"✅ 새 사용자 생성 완료 (ID: {user_id})")
            return user_id
        elif response.status_code == 400:
            # 이미 존재하면 기존 사용자 조회
            print("사용자가 이미 존재합니다. 기존 사용자 찾는 중...")
            # 로그인으로 사용자 ID 얻기
            login_response = requests.post(
                f"{BASE_URL}/users/login",
                params={
                    "email": "test_simulation@example.com",
                    "password": "test1234"
                },
                timeout=10
            )
            
            if login_response.status_code == 200:
                result = login_response.json()
                user_id = result.get("user_id") or result.get("user", {}).get("id")
                print(f"✅ 사용자 ID 확인 (ID: {user_id})")
                return user_id
            else:
                # 모든 사용자 조회해서 첫 번째 사용자 사용
                all_users = requests.get(f"{BASE_URL}/users/", timeout=10)
                if all_users.status_code == 200 and all_users.json():
                    user_id = all_users.json()[0].get("id")
                    print(f"✅ 기존 사용자 사용 (ID: {user_id})")
                    return user_id
        
        print(f"⚠️  사용자 생성 실패: {response.status_code}")
        print(f"응답: {response.text[:200]}")
        # 기존 사용자 사용 시도
        try:
            all_users = requests.get(f"{BASE_URL}/users/", timeout=10)
            if all_users.status_code == 200 and all_users.json():
                user_id = all_users.json()[0].get("id")
                print(f"✅ 기존 사용자 사용 (ID: {user_id})")
                return user_id
        except:
            pass
        return None
    except Exception as e:
        print(f"⚠️  에러: {e}")
        # 기존 사용자 사용 시도
        try:
            all_users = requests.get(f"{BASE_URL}/users/", timeout=10)
            if all_users.status_code == 200 and all_users.json():
                user_id = all_users.json()[0].get("id")
                print(f"✅ 기존 사용자 사용 (ID: {user_id})")
                return user_id
        except:
            pass
        return None

def run_simulation(user_id: int, policy_id: str, additional_inputs: dict):
    """시뮬레이션 실행"""
    print("시뮬레이션 실행 중...")
    print(f"추가 입력 변수: {json.dumps(additional_inputs, indent=2, ensure_ascii=False)}")
    
    try:
        response = requests.post(
            f"{BASE_URL}/simulations/user/{user_id}/policy/{policy_id}",
            json=additional_inputs,
            timeout=180
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ 시뮬레이션 실패: {response.status_code}")
            print(f"응답: {response.text[:500]}")
            return None
    except Exception as e:
        print(f"❌ 에러: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    """메인 실행 함수"""
    
    print_section("추가 입력이 필요한 정책 시뮬레이션 테스트")
    
    # 1. 서버 확인
    print_section("1. 서버 상태 확인")
    if not check_server():
        print("❌ 서버가 실행되지 않았습니다.")
        print("   먼저 서버를 시작해주세요: uvicorn app.main:app --reload --port 8080")
        return
    
    print("✅ 서버 연결 확인")
    
    # 2. 정책 목록 조회
    print_section("2. 정책 목록 조회")
    policies = get_policies(limit=50)
    
    if not policies:
        print("❌ 정책이 없습니다. 먼저 크롤링을 실행해주세요.")
        return
    
    print(f"✅ 총 {len(policies)}개 정책 발견")
    
    # 3. 추가 입력이 필요한 정책 찾기
    print_section("3. 추가 입력이 필요한 정책 찾기")
    print("정책을 확인하여 추가 입력이 필요한 정책을 찾는 중...")
    
    selected_policy = None
    required_inputs_data = None
    
    # 처음 10개 정책 중에서 추가 입력이 필요한 것 찾기
    for i, policy in enumerate(policies[:10], 1):
        policy_id = policy.get('policy_id')
        policy_title = policy.get('title', '제목 없음')
        
        print(f"\n[{i}/10] 정책 확인 중: {policy_title[:50]}")
        
        required_inputs = get_required_inputs(policy_id)
        
        if required_inputs:
            requires_input = required_inputs.get('requires_additional_inputs', False)
            fields = required_inputs.get('required_fields', [])
            
            if requires_input and len(fields) > 0:
                print(f"✅ 추가 입력이 필요한 정책 발견!")
                print(f"   필요 필드: {len(fields)}개")
                selected_policy = policy
                required_inputs_data = required_inputs
                break
            else:
                print(f"   추가 입력 불필요: {required_inputs.get('reason', 'N/A')[:50]}")
        
        time.sleep(1)  # API 부하 방지
    
    if not selected_policy:
        print("\n⚠️  추가 입력이 필요한 정책을 찾지 못했습니다.")
        print("   다른 정책들을 확인하거나, 이미 크롤링된 정책의 ID를 직접 입력해주세요.")
        return
    
    # 4. 추가 입력 변수 정보 출력
    print_section("4. 필요한 추가 입력 변수 확인")
    policy_id = selected_policy.get('policy_id')
    policy_title = selected_policy.get('title', '제목 없음')
    
    print(f"정책 ID: {policy_id}")
    print(f"정책 제목: {policy_title}")
    print()
    
    fields = required_inputs_data.get('required_fields', [])
    print(f"✅ 필요한 추가 입력 변수: {len(fields)}개")
    print("-" * 70)
    
    # 입력 변수 예시 값 준비
    additional_inputs = {}
    
    for i, field in enumerate(fields, 1):
        field_name = field.get('field_name', '')
        field_label = field.get('field_label', '')
        field_type = field.get('field_type', '')
        description = field.get('description', '')
        unit = field.get('unit', '')
        example_value = field.get('example_value')
        
        print(f"\n  {i}. {field_label} ({field_name})")
        print(f"     타입: {field_type}")
        if unit:
            print(f"     단위: {unit}")
        if description:
            print(f"     설명: {description}")
        if example_value is not None:
            print(f"     예시 값: {example_value}")
            additional_inputs[field_name] = example_value
        elif field_type == 'number':
            # 숫자 타입이면 기본값 0
            additional_inputs[field_name] = 0
            print(f"     기본값: 0 (예시 값 없음)")
        elif field_type == 'boolean':
            additional_inputs[field_name] = False
            print(f"     기본값: false (예시 값 없음)")
        elif field_type == 'text':
            additional_inputs[field_name] = ""
            print(f"     기본값: \"\" (예시 값 없음)")
    
    print()
    print("=" * 70)
    print("추가 입력 변수 요약:")
    print(json.dumps(additional_inputs, indent=2, ensure_ascii=False))
    
    # 5. 테스트 사용자 생성
    print_section("5. 테스트 사용자 준비")
    user_id = create_test_user()
    
    if not user_id:
        print("❌ 사용자 생성 실패")
        return
    
    # 6. 시뮬레이션 실행
    print_section("6. 시뮬레이션 실행")
    print(f"사용자 ID: {user_id}")
    print(f"정책 ID: {policy_id}")
    print(f"추가 입력 변수: {len(additional_inputs)}개")
    print()
    
    simulation_result = run_simulation(
        user_id=user_id,
        policy_id=policy_id,
        additional_inputs=additional_inputs
    )
    
    if simulation_result:
        print("\n✅ 시뮬레이션 완료!")
        print("=" * 70)
        
        # 결과 출력
        explanation = simulation_result.get('explanation', '')
        baseline = simulation_result.get('baseline_result', {})
        reform = simulation_result.get('reform_result', {})
        delta = simulation_result.get('delta', {})
        visualization = simulation_result.get('visualization_data', {})
        
        print("\n📝 개인 맞춤 설명:")
        print("-" * 70)
        print(explanation)
        print()
        
        if baseline or reform:
            print("\n📊 시뮬레이션 결과:")
            print("-" * 70)
            if baseline:
                print(f"현행: {baseline}")
            if reform:
                print(f"개정 후: {reform}")
            if delta:
                print(f"변화: {delta}")
        
        if visualization:
            print("\n📈 시각화 데이터:")
            print("-" * 70)
            print(json.dumps(visualization, indent=2, ensure_ascii=False)[:1000])
            if len(json.dumps(visualization, ensure_ascii=False)) > 1000:
                print("... (더 많은 데이터)")
    else:
        print("❌ 시뮬레이션 실패")
    
    # 최종 요약
    print_section("✅ 테스트 완료!")
    print(f"""
    ✅ 정책 선택: {policy_title[:50]}
    ✅ 추가 입력 변수: {len(fields)}개
    ✅ 시뮬레이션: {'성공' if simulation_result else '실패'}
    
    전체 워크플로우 테스트 완료! 🎉
    """)


if __name__ == "__main__":
    main()

