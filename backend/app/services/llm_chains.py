"""
LangChain과 LangGraph를 활용한 정책 분석 체인
입법예고안 분석, 변수 추출, 설명 생성 등을 위한 LLM 워크플로우
"""
from typing import Dict, List, Optional, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser, BaseOutputParser
from pydantic import BaseModel, Field
import json
from app.core.config import settings


# ==================== Pydantic 모델 정의 ====================

class PolicyVariables(BaseModel):
    """정책 변수 구조"""
    category: str = Field(description="정책 카테고리 (세금/복지/교통/보건/환경 등)")
    tax_items: List[str] = Field(default=[], description="변경되는 세목/항목 목록")
    baseline_values: Dict[str, Any] = Field(default={}, description="현행 값 (기존 세율, 보험료율 등)")
    reform_values: Dict[str, Any] = Field(default={}, description="개정 값 (변경될 세율, 보험료율 등)")
    effective_period: Optional[str] = Field(default=None, description="적용 기간")
    target_groups: List[str] = Field(default=[], description="영향받는 대상 그룹")
    formula: Optional[str] = Field(default=None, description="계산 공식")


class RequiredInputField(BaseModel):
    """정책 시뮬레이션에 필요한 입력 필드"""
    field_name: str = Field(description="필드 이름 (예: monthly_transport_fee, annual_income)")
    field_label: str = Field(description="사용자에게 보여줄 라벨 (예: 월 교통비)")
    field_type: str = Field(description="필드 타입 (number, integer, string, boolean)")
    description: str = Field(description="필드 설명 및 입력 가이드")
    required: bool = Field(default=True, description="필수 여부")
    unit: Optional[str] = Field(default=None, description="단위 (예: 원, 만원, 회)")
    example_value: Optional[Any] = Field(default=None, description="예시 값")


class PolicyRequiredInputs(BaseModel):
    """정책별 필요한 추가 입력 변수"""
    policy_id: str = Field(description="정책 ID")
    required_fields: List[RequiredInputField] = Field(default=[], description="필요한 입력 필드 목록")
    reason: str = Field(description="이 입력이 필요한 이유")


class PolicyAnalysis(BaseModel):
    """정책 분석 결과 구조"""
    summary: str = Field(description="정책 요약")
    key_changes: List[str] = Field(description="주요 변경사항")
    variables: PolicyVariables = Field(description="정책 변수")
    impact_description: str = Field(description="영향 설명")


# ==================== LangChain 체인 클래스 ====================

class PolicyAnalysisChain:
    """정책 분석을 위한 LangChain 체인"""
    
    def __init__(
        self,
        model_name: str = "gpt-4",
        temperature: float = 0.3,
        api_key: Optional[str] = None
    ):
        """
        Args:
            model_name: 사용할 LLM 모델명
            temperature: 모델 온도 설정
            api_key: OpenAI API 키 (없으면 설정에서 가져옴)
        """
        api_key = api_key or settings.OPENAI_API_KEY
        if not api_key:
            raise ValueError("OpenAI API 키가 필요합니다. OPENAI_API_KEY 환경변수를 설정하세요.")
        
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=temperature,
            openai_api_key=api_key
        )
        
        # Output Parser 설정
        self.variable_parser = PydanticOutputParser(pydantic_object=PolicyVariables)
        self.analysis_parser = PydanticOutputParser(pydantic_object=PolicyAnalysis)
        self.required_inputs_parser = PydanticOutputParser(pydantic_object=PolicyRequiredInputs)
        
        # 프롬프트 템플릿 초기화
        self._init_prompts()
        
        # 체인 초기화
        self._init_chains()
    
    def _init_prompts(self):
        """프롬프트 템플릿 초기화"""
        # 변수 추출 프롬프트
        self.variable_extraction_prompt = ChatPromptTemplate.from_messages([
            ("system", """당신은 입법예고안 분석 전문가입니다.
            주어진 입법예고안 텍스트에서 정책 변수를 정확히 추출하세요.
            
            {format_instructions}"""),
            ("human", """다음 입법예고안을 분석하여 변수를 추출하세요:

{policy_text}""")
        ])
        
        # 요약 프롬프트
        self.summary_prompt = ChatPromptTemplate.from_messages([
            ("system", """당신은 입법예고안 요약 전문가입니다.
            주어진 입법예고안을 간결하고 명확하게 요약해주세요.
            주요 내용, 변경사항, 영향 등을 포함하세요."""),
            ("human", """다음 입법예고안을 요약해주세요:

{policy_text}""")
        ])
        
        # 필요한 입력 변수 추출 프롬프트
        self.required_inputs_prompt = ChatPromptTemplate.from_messages([
                ("system", """당신은 정책 시뮬레이션 입력 분석 전문가입니다.
                주어진 정책 본문을 분석하여, 이 정책의 시뮬레이션을 위해 사용자로부터 추가로 입력받아야 할 정보를 판단하세요.
                
                기본 사용자 프로필에는 이미 다음 정보만 있습니다:
                - 나이
                - 성별
                - 거주지역
                - 결혼여부
                
                이 기본 정보만으로는 부족할 수 있으므로, 정책별로 필요한 추가 정보를 입력받아야 할 수 있습니다.
                예를 들어:
                - 교통 정책: 월 교통비, 월 이용 횟수
                - 세금 정책: 연간 소득, 공제 항목, 소득원
                - 복지 정책: 가족 구성원 상세 정보, 건강 상태
                - 주거 정책: 주택 유형, 거주 형태, 임대료/매매가
                
                하지만 일부 정책은 개인의 생활, 세금, 복지 등에 직접적인 영향을 미치지 않는 경우가 있습니다:
                - 행정조직 개편, 제도 운영 관련 개정안
                - 법률 구조/절차 변경만 하는 정책
                - 정부 기관 내부 규정 변경
                - 개인 생활과 무관한 정책
                
                이런 경우에는 required_fields를 빈 리스트로 반환하고, reason에 왜 추가 입력이 필요 없는지 명확하고 친절하게 설명해주세요.
                
                {format_instructions}"""),
                ("human", """다음 정책의 시뮬레이션을 위해 필요한 추가 입력 정보를 판단하세요:
                
                정책 제목: {policy_title}
                
                정책 본문:
                {policy_content}
                
                위 정책을 분석하여:
                1. 사용자에게 추가로 입력받아야 할 정보가 있다면 required_fields에 추출하세요.
                2. 추가 입력이 필요 없다면 required_fields를 빈 리스트로 반환하고, reason에 다음 형식으로 명확하게 설명하세요:
                
                   "이 정책은 [정책 유형 설명]입니다.
                   [왜 개인에게 직접적인 영향을 미치지 않는지]
                   추가 입력 없이 기본 정보만으로 이해할 수 있습니다."
                
                예시:
                "이 정책은 행정조직 개편과 같은 제도 운영 관련 개정안입니다.
                개인의 생활, 세금, 복지 등에 직접적인 영향을 미치지 않으므로
                추가 입력 없이 기본 정보만으로 이해할 수 있습니다."
                
                reason은 UI에 직접 표시될 텍스트이므로, 사용자가 이해하기 쉽고 친절한 문구로 작성해주세요.""")
            ])
        
        # 영향 설명 프롬프트
        self.impact_prompt = ChatPromptTemplate.from_messages([
            ("system", """당신은 정책 영향 설명 전문가입니다.
            시뮬레이션 결과를 바탕으로 사용자에게 이해하기 쉬운 설명을 제공하세요."""),
            ("human", """시뮬레이션 결과:
{simulation_result}

위 결과를 바탕으로 사용자에게 설명해주세요.""")
        ])
    
    def _init_chains(self):
        # LLM 직접 호출 방식 사용 (LLMChain 대신)
        pass
    
    def extract_required_inputs(
        self,
        policy_title: str,
        policy_content: str,
        policy_id: str
    ) -> PolicyRequiredInputs:
        """
        정책 본문을 분석하여 시뮬레이션에 필요한 추가 입력 변수 추출
        
        Args:
            policy_title: 정책 제목
            policy_content: 정책 본문
            policy_id: 정책 ID
            
        Returns:
            PolicyRequiredInputs: 필요한 입력 필드 목록
        """
        try:
            # 프롬프트에 format_instructions 추가
            prompt_with_format = self.required_inputs_prompt.partial(
                format_instructions=self.required_inputs_parser.get_format_instructions()
            )
            
            # LLM 호출
            messages = prompt_with_format.format_messages(
                policy_title=policy_title,
                policy_content=policy_content[:3000]  # 너무 길면 잘라냄
            )
            response = self.llm.invoke(messages)
            
            # 파싱
            content = response.content if hasattr(response, 'content') else str(response)
            parsed = self.required_inputs_parser.parse(content)
            
            # policy_id 설정
            parsed.policy_id = policy_id
            
            return parsed
            
        except Exception as e:
            print(f"필요한 입력 변수 추출 에러: {e}")
            import traceback
            traceback.print_exc()
            # 기본값 반환 (추가 입력 불필요)
            return PolicyRequiredInputs(
                policy_id=policy_id,
                required_fields=[],
                reason="분석 중 오류가 발생했습니다. 기본 프로필 정보만으로 시뮬레이션합니다."
            )
    
    def extract_variables(self, policy_text: str) -> PolicyVariables:
        """
        정책 텍스트에서 변수 추출
        
        Args:
            policy_text: 입법예고안 텍스트
            
        Returns:
            PolicyVariables: 추출된 정책 변수
        """
        try:
            # 프롬프트에 format_instructions 추가
            prompt_with_format = self.variable_extraction_prompt.partial(
                format_instructions=self.variable_parser.get_format_instructions()
            )
            
            # LLM 호출
            messages = prompt_with_format.format_messages(policy_text=policy_text)
            response = self.llm.invoke(messages)
            
            # 파싱
            content = response.content if hasattr(response, 'content') else str(response)
            parsed = self.variable_parser.parse(content)
            return parsed
            
        except Exception as e:
            print(f"변수 추출 에러: {e}")
            # 기본값 반환
            return PolicyVariables(
                category="기타",
                tax_items=[],
                baseline_values={},
                reform_values={},
                target_groups=[],
                formula=None
            )
    
    def summarize_policy(self, policy_text: str) -> str:
        """
        정책 텍스트 요약
        """
        try:
            # LLM 직접 호출 (chain.run 대신)
            messages = self.summary_prompt.format_messages(policy_text=policy_text)
            response = self.llm.invoke(messages)
            summary = response.content if hasattr(response, 'content') else str(response)
            return summary.strip()
        except Exception as e:
            print(f"요약 생성 에러: {e}")
            import traceback
            traceback.print_exc()
            return "요약을 생성할 수 없습니다."
    
    def generate_impact_explanation(
        self,
        simulation_result: Dict[str, Any],
        policy_info: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        시뮬레이션 결과 기반 영향 설명 생성
        
        Args:
            simulation_result: 시뮬레이션 결과
            policy_info: 정책 정보 (선택사항)
            
        Returns:
            str: 영향 설명
        """
        try:
            result_str = json.dumps(simulation_result, ensure_ascii=False, indent=2)
            messages = self.impact_prompt.format_messages(simulation_result=result_str)
            response = self.llm.invoke(messages)
            explanation = response.content if hasattr(response, 'content') else str(response)
            return explanation.strip()
        except Exception as e:
            print(f"영향 설명 생성 에러: {e}")
            return "설명을 생성할 수 없습니다."
    
    def analyze_policy(self, policy_text: str) -> Dict[str, Any]:
        """
        정책 전체 분석 (변수 추출 + 요약)
        
        Args:
            policy_text: 입법예고안 텍스트
            
        Returns:
            Dict: 분석 결과
        """
        try:
            # 병렬로 변수 추출과 요약 수행
            variables = self.extract_variables(policy_text)
            summary = self.summarize_policy(policy_text)
            
            # 주요 변경사항 추출
            key_changes = []
            if variables.tax_items:
                key_changes.extend(variables.tax_items)
            
            # 영향 설명 생성
            impact_description = f"{variables.category} 분야 정책으로, "
            if variables.target_groups:
                impact_description += f"{', '.join(variables.target_groups)}에 영향을 미칩니다."
            
            return {
                "summary": summary,
                "key_changes": key_changes,
                "variables": variables.model_dump(),
                "impact_description": impact_description
            }
        except Exception as e:
            print(f"정책 분석 에러: {e}")
            return {
                "summary": "분석 중 오류가 발생했습니다.",
                "key_changes": [],
                "variables": {},
                "impact_description": ""
            }


# ==================== 유틸리티 함수 ====================

def create_policy_chain(
    model_name: str = "gpt-4",
    temperature: float = 0.3
) -> PolicyAnalysisChain:
    """
    PolicyAnalysisChain 인스턴스 생성 헬퍼 함수
    
    Args:
        model_name: 사용할 LLM 모델명
        temperature: 모델 온도 설정
        
    Returns:
        PolicyAnalysisChain: 체인 인스턴스
    """
    return PolicyAnalysisChain(model_name=model_name, temperature=temperature)
