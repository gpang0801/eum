"""
PDF 기반 RAG (Retrieval-Augmented Generation) 시스템
입법예고안 PDF를 임베딩하고 유사도 검색을 통해 관련 정책 추천
"""
import os
import json
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import pickle
import numpy as np

from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
import faiss
from pydantic import BaseModel, Field

from app.core.config import settings


class FamilyMember(BaseModel):
    """가족 구성원 정보"""
    age: Optional[int] = Field(None, description="나이")
    monthly_income: Optional[int] = Field(None, description="월평균 소득 (만원)")


class UserProfile(BaseModel):
    """사용자 프로필 모델"""
    tax_year: Optional[int] = Field(None, description="세무 연도")
    married: Optional[bool] = Field(None, description="결혼 여부")
    gender: Optional[str] = Field(None, description="성별 (남/여)")
    military_service: Optional[str] = Field(None, description="군복무 상태 (유/무/복무중)")
    dependents: Optional[int] = Field(None, description="부양가족 수 (자녀 수)")
    region: Optional[str] = Field(None, description="거주 지역 (시/도)")
    
    # 사용자 본인 정보
    age: Optional[int] = Field(None, description="사용자 나이")
    monthly_income: Optional[int] = Field(None, description="사용자 월평균 소득 (만원)")
    occupation: Optional[str] = Field(None, description="직업")
    
    # 배우자 정보
    spouse: Optional[FamilyMember] = Field(None, description="배우자 정보")
    
    # 자녀 정보 (리스트로 N명)
    children: Optional[List[FamilyMember]] = Field(None, description="자녀 정보 리스트")
    
    # 하위 호환성을 위한 레거시 필드
    @property
    def income(self) -> Optional[int]:
        """하위 호환성을 위한 income 속성"""
        return self.monthly_income
    
    @property
    def children_count(self) -> int:
        """자녀 수 반환"""
        if self.children:
            return len(self.children)
        return self.dependents or 0


class PolicyRecommendation(BaseModel):
    """정책 추천 결과"""
    policy_id: str
    title: str
    relevance_score: float
    summary: str
    matched_chunks: List[Dict[str, Any]]


class PersonalizedPolicyAnalysis(BaseModel):
    """개인 맞춤 정책 분석 결과"""
    policy_id: str
    title: str
    summary: str
    personalized_summary: str
    impact_data: Dict[str, Any]  # 시각화용 데이터
    key_metrics: Dict[str, Any]  # 주요 지표 (금액, 변화율 등)
    comparison: Dict[str, Any]  # 비교 데이터


class PolicyRAGSystem:
    """
    PDF 기반 정책 RAG 시스템
    - PDF 로드 및 텍스트 추출
    - 텍스트 청킹
    - 임베딩 생성 및 벡터 DB 구축
    - 유사도 기반 검색
    - 사용자 프로필 기반 가중치 추천
    """
    
    def __init__(
        self,
        embeddings_model: str = "text-embedding-3-small",
        llm_model: str = "gpt-4",
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        vector_store_path: str = "./vector_store"
    ):
        """
        Args:
            embeddings_model: 임베딩 모델명
            llm_model: LLM 모델명
            chunk_size: 청크 크기
            chunk_overlap: 청크 오버랩 크기
            vector_store_path: 벡터 스토어 저장 경로
        """
        api_key = settings.OPENAI_API_KEY
        if not api_key:
            raise ValueError("OpenAI API 키가 필요합니다. OPENAI_API_KEY 환경변수를 설정하세요.")
        
        # 임베딩 모델 초기화
        self.embeddings = OpenAIEmbeddings(
            model=embeddings_model,
            openai_api_key=api_key
        )
        
        # LLM 초기화
        self.llm = ChatOpenAI(
            model=llm_model,
            temperature=0.3,
            openai_api_key=api_key
        )
        
        # 텍스트 스플리터
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
        # 벡터 스토어 경로
        self.vector_store_path = Path(vector_store_path)
        self.vector_store_path.mkdir(parents=True, exist_ok=True)
        
        # FAISS 인덱스와 메타데이터
        self.index: Optional[faiss.Index] = None
        self.documents: List[Document] = []
        self.metadata: List[Dict[str, Any]] = []
        
        # 프롬프트 초기화
        self._init_prompts()
        
        # 기존 벡터 스토어 로드 시도
        self._load_vector_store()
    
    def _init_prompts(self):
        """프롬프트 템플릿 초기화"""
        
        # 문서 요약 프롬프트
        self.summary_prompt = ChatPromptTemplate.from_messages([
            ("system", """당신은 정책 전문가입니다. 
            주어진 입법예고안 문서 청크들을 기반으로 해당 정책의 핵심 내용을 요약해주세요.
            사용자가 이해하기 쉽고 명확하게 작성해주세요."""),
            ("human", """다음은 입법예고안 문서에서 추출된 관련 내용입니다:

{document_chunks}

이 정책의 핵심 내용을 요약해주세요:
1. 정책 제목 및 목적
2. 주요 변경 사항
3. 영향을 받는 대상
4. 예상 효과""")
        ])
        
        # 사용자 맞춤 설명 프롬프트
        self.personalized_prompt = ChatPromptTemplate.from_messages([
            ("system", """당신은 정책 안내 전문가입니다.
            사용자의 프로필 정보를 바탕으로 해당 정책이 사용자에게 미치는 영향을 개인화하여 설명해주세요."""),
            ("human", """정책 정보:
{policy_info}

사용자 프로필:
{user_profile}

위 정책이 이 사용자에게 미치는 영향을 구체적으로 설명해주세요.""")
        ])
    
    def load_pdf(self, pdf_path: str) -> List[Document]:
        """
        PDF 파일 로드 및 텍스트 추출
        
        Args:
            pdf_path: PDF 파일 경로
            
        Returns:
            List[Document]: 추출된 문서 리스트
        """
        try:
            loader = PyPDFLoader(pdf_path)
            documents = loader.load()
            return documents
        except Exception as e:
            print(f"PDF 로드 에러: {e}")
            return []
    
    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """
        문서를 청크로 분할
        
        Args:
            documents: 원본 문서 리스트
            
        Returns:
            List[Document]: 청크로 분할된 문서 리스트
        """
        chunks = []
        for doc in documents:
            doc_chunks = self.text_splitter.split_documents([doc])
            chunks.extend(doc_chunks)
        return chunks
    
    def create_embeddings(self, documents: List[Document]) -> np.ndarray:
        """
        문서 임베딩 생성
        
        Args:
            documents: 문서 리스트
            
        Returns:
            np.ndarray: 임베딩 벡터 배열
        """
        texts = [doc.page_content for doc in documents]
        embeddings_list = self.embeddings.embed_documents(texts)
        return np.array(embeddings_list).astype('float32')
    
    def build_vector_store(
        self,
        documents: List[Document],
        metadata_list: Optional[List[Dict[str, Any]]] = None
    ):
        """
        벡터 스토어 구축
        
        Args:
            documents: 문서 리스트
            metadata_list: 문서별 메타데이터 리스트
        """
        # 문서 청킹
        print(f"총 {len(documents)}개 문서 청킹 중...")
        chunks = self.chunk_documents(documents)
        print(f"청크 개수: {len(chunks)}")
        
        # 임베딩 생성
        print("임베딩 생성 중...")
        embeddings = self.create_embeddings(chunks)
        dimension = embeddings.shape[1]
        
        # FAISS 인덱스 생성
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(embeddings)
        
        # 문서 및 메타데이터 저장
        self.documents = chunks
        self.metadata = metadata_list or [{} for _ in chunks]
        
        print(f"벡터 스토어 구축 완료: {len(chunks)}개 청크")
    
    def add_pdf_to_store(
        self,
        pdf_path: str,
        policy_id: str,
        policy_title: str,
        additional_metadata: Optional[Dict[str, Any]] = None
    ):
        """
        PDF를 로드하여 벡터 스토어에 추가
        
        Args:
            pdf_path: PDF 파일 경로
            policy_id: 정책 ID
            policy_title: 정책 제목
            additional_metadata: 추가 메타데이터
        """
        # PDF 로드
        documents = self.load_pdf(pdf_path)
        if not documents:
            raise ValueError(f"PDF를 로드할 수 없습니다: {pdf_path}")
        
        # 메타데이터 추가
        metadata = {
            "policy_id": policy_id,
            "policy_title": policy_title,
            "source": pdf_path,
            **(additional_metadata or {})
        }
        
        # 기존 문서에 추가
        for doc in documents:
            doc.metadata.update(metadata)
        
        # 기존 인덱스가 있으면 추가, 없으면 새로 생성
        if self.index is not None:
            # 기존 문서에 추가
            self.documents.extend(documents)
            
            # 새 문서 청킹
            new_chunks = self.chunk_documents(documents)
            
            # 새 청크에 메타데이터 추가
            for chunk in new_chunks:
                chunk.metadata.update(metadata)
            
            # 임베딩 생성 및 추가
            new_embeddings = self.create_embeddings(new_chunks)
            self.index.add(new_embeddings)
            
            # 문서 및 메타데이터 저장
            self.documents.extend(new_chunks)
            self.metadata.extend([metadata] * len(new_chunks))
            
            print(f"벡터 스토어에 추가 완료: {len(new_chunks)}개 청크")
        else:
            # 새로 구축
            self.build_vector_store(documents, [metadata] * len(documents))
    
    def add_text_to_store(
        self,
        text: str,
        policy_id: str,
        policy_title: str,
        additional_metadata: Optional[Dict[str, Any]] = None
    ):
        """
        텍스트 본문을 벡터 스토어에 추가
        크롤링한 입법예고안 본문을 직접 추가할 때 사용
        
        Args:
            text: 입법예고안 본문 텍스트
            policy_id: 정책 ID
            policy_title: 정책 제목
            additional_metadata: 추가 메타데이터 (category, department, region 등)
        """
        from langchain_core.documents import Document
        
        # Document 생성
        metadata = {
            "policy_id": policy_id,
            "policy_title": policy_title,
            "source": "crawler",
            **(additional_metadata or {})
        }
        
        document = Document(page_content=text, metadata=metadata)
        
        # 기존 인덱스가 있으면 추가, 없으면 새로 생성
        if self.index is not None:
            # 문서 청킹
            new_chunks = self.chunk_documents([document])
            
            # 새 청크에 메타데이터 추가
            for chunk in new_chunks:
                chunk.metadata.update(metadata)
            
            # 임베딩 생성 및 추가
            new_embeddings = self.create_embeddings(new_chunks)
            self.index.add(new_embeddings)
            
            # 문서 및 메타데이터 저장
            self.documents.extend(new_chunks)
            self.metadata.extend([metadata] * len(new_chunks))
            
            print(f"벡터 스토어에 추가 완료: {len(new_chunks)}개 청크 (정책: {policy_title})")
        else:
            # 새로 구축
            self.build_vector_store([document], [metadata])
    
    def search_similar(
        self,
        query: str,
        k: int = 5,
        score_threshold: float = 0.0
    ) -> List[Tuple[Document, float, Dict[str, Any]]]:
        """
        유사도 기반 문서 검색
        
        Args:
            query: 검색 쿼리
            k: 반환할 문서 개수
            score_threshold: 최소 유사도 점수
            
        Returns:
            List[Tuple[Document, float, Dict]]: (문서, 거리, 메타데이터) 튜플 리스트
        """
        if self.index is None or len(self.documents) == 0:
            raise ValueError("벡터 스토어가 구축되지 않았습니다. 먼저 build_vector_store()를 호출하세요.")
        
        # 쿼리 임베딩
        query_embedding = np.array([self.embeddings.embed_query(query)]).astype('float32')
        
        # 유사도 검색
        distances, indices = self.index.search(query_embedding, k)
        
        # 결과 정리
        results = []
        for i, (distance, idx) in enumerate(zip(distances[0], indices[0])):
            if idx < len(self.documents):
                # L2 거리를 유사도 점수로 변환 (0~1 범위)
                # 거리가 작을수록 유사도가 높음
                similarity_score = 1.0 / (1.0 + distance)
                
                if similarity_score >= score_threshold:
                    doc = self.documents[idx]
                    metadata = self.metadata[idx] if idx < len(self.metadata) else {}
                    results.append((doc, similarity_score, metadata))
        
        return results
    
    def calculate_profile_weights(self, user_profile: UserProfile) -> Dict[str, float]:
        """
        사용자 프로필 기반 가중치 계산
        20대 학생 → 교육·교통·노동 분야 ↑
        자영업자 → 조세·상권 분야 ↑
        지역 → 해당 지자체 입법예고 ↑
        
        Args:
            user_profile: 사용자 프로필
            
        Returns:
            Dict[str, float]: 카테고리별 가중치
        """
        weights = {
            "세금": 0.1,
            "복지": 0.1,
            "교통": 0.1,
            "보건": 0.1,
            "교육": 0.1,
            "주거": 0.1,
            "환경": 0.1,
            "고용": 0.1,
            "기타": 0.1
        }
        
        # 직업 기반 가중치 (우선순위 높음)
        is_student = False
        is_self_employed = False
        
        if user_profile.occupation:
            occupation_lower = user_profile.occupation.lower()
            if "학생" in occupation_lower or "대학생" in occupation_lower or "대학" in occupation_lower:
                is_student = True
                weights["교육"] += 0.3
                weights["교통"] += 0.25
                weights["고용"] += 0.2  # 노동 분야
            elif "자영업" in occupation_lower or "사업" in occupation_lower or "상권" in occupation_lower:
                is_self_employed = True
                weights["세금"] += 0.3  # 조세 분야
                weights["기타"] += 0.2  # 상권 분야
            elif "공무원" in occupation_lower or "공기업" in occupation_lower:
                weights["고용"] += 0.25
            elif "농업" in occupation_lower or "농부" in occupation_lower:
                weights["세금"] += 0.15
                weights["환경"] += 0.2
            elif "직장인" in occupation_lower or "회사원" in occupation_lower:
                weights["세금"] += 0.15
                weights["교통"] += 0.15
        
        # 나이 기반 가중치 (학생이 아닐 경우)
        if user_profile.age and not is_student:
            if user_profile.age < 30:
                weights["교육"] += 0.2
                weights["고용"] += 0.2
                weights["교통"] += 0.15
            elif user_profile.age < 50:
                weights["세금"] += 0.15
                weights["고용"] += 0.15
                weights["주거"] += 0.1
            else:
                weights["복지"] += 0.25
                weights["보건"] += 0.2
        
        # 군복무 기반 가중치
        if user_profile.military_service:
            military_status = user_profile.military_service.lower()
            if military_status in ["유", "복무중"]:
                weights["복지"] += 0.15
                weights["세금"] += 0.1
        
        # 결혼 여부 및 가족 구성 기반 가중치
        total_income = user_profile.monthly_income or 0
        if user_profile.married and user_profile.spouse:
            total_income += (user_profile.spouse.monthly_income or 0)
            # 배우자 나이 기반 가중치
            if user_profile.spouse.age:
                if user_profile.spouse.age < 30:
                    weights["주거"] += 0.1
                elif user_profile.spouse.age >= 50:
                    weights["보건"] += 0.1
        
        # 자녀 수 기반 가중치 (부양가족/자녀)
        children_count = user_profile.children_count
        if children_count > 0:
            weights["교육"] += 0.2 * min(children_count, 3) / 3  # 최대 0.2
            weights["복지"] += 0.15 * min(children_count, 3) / 3  # 최대 0.15
            
            # 자녀 나이 기반 가중치
            if user_profile.children:
                has_school_age = any(child.age and 6 <= child.age <= 18 for child in user_profile.children)
                if has_school_age:
                    weights["교육"] += 0.1
        
        # 소득 기반 가중치 (월평균 소득, 만원 단위)
        if total_income > 0:
            if total_income < 300:
                weights["복지"] += 0.2
                weights["세금"] += 0.1
            elif total_income > 1000:
                weights["세금"] += 0.2
                weights["주거"] += 0.1
        
        # 지역 기반 가중치 (메타데이터의 region 필드와 매칭)
        # 지역 정보는 메타데이터로 전달되어 검색 시 필터링됨
        # 가중치에 직접 반영하기보다는 검색 쿼리에 포함
        
        # 정규화
        total = sum(weights.values())
        if total > 0:
            weights = {k: v / total for k, v in weights.items()}
        
        return weights
    
    def recommend_policies(
        self,
        user_profile: UserProfile,
        query: Optional[str] = None,
        top_k: int = 5
    ) -> List[PolicyRecommendation]:
        """
        사용자 프로필 기반 정책 추천
        
        Args:
            user_profile: 사용자 프로필
            query: 추가 검색 쿼리 (선택사항)
            top_k: 추천할 정책 개수
            
        Returns:
            List[PolicyRecommendation]: 추천 정책 리스트
        """
        # 프로필 기반 가중치 계산
        weights = self.calculate_profile_weights(user_profile)
        
        # 검색 쿼리 생성
        if not query:
            # 프로필 기반 쿼리 자동 생성
            query_parts = []
            if user_profile.age:
                query_parts.append(f"{user_profile.age}세")
            if user_profile.gender:
                query_parts.append(user_profile.gender)
            if user_profile.occupation:
                query_parts.append(user_profile.occupation)
            if user_profile.military_service and user_profile.military_service.lower() in ["유", "복무중"]:
                query_parts.append("군복무")
            if user_profile.married:
                query_parts.append("기혼")
            if user_profile.children_count > 0:
                query_parts.append(f"자녀{user_profile.children_count}명")
            
            query = " ".join(query_parts) if query_parts else "정책"
        
        # 가중치가 높은 카테고리 포함
        top_categories = sorted(weights.items(), key=lambda x: x[1], reverse=True)[:3]
        category_query = " ".join([cat for cat, _ in top_categories])
        full_query = f"{query} {category_query}"
        
        # 지역 정보를 쿼리에 추가
        if user_profile.region:
            full_query = f"{full_query} {user_profile.region}"
        
        # 유사도 검색
        search_results = self.search_similar(full_query, k=top_k * 5)
        
        # 정책별로 그룹화 및 점수 집계
        policy_scores: Dict[str, Dict[str, Any]] = {}
        
        for doc, similarity_score, metadata in search_results:
            # 지역 필터링 (지역이 지정된 경우)
            if user_profile.region:
                policy_region = metadata.get("region", "")
                if policy_region and user_profile.region.lower() not in policy_region.lower():
                    # 지역이 일치하지 않으면 점수 약간 감소
                    similarity_score *= 0.9
            
            policy_id = metadata.get("policy_id", "unknown")
            policy_title = metadata.get("policy_title", "제목 없음")
            
            if policy_id not in policy_scores:
                policy_scores[policy_id] = {
                    "policy_id": policy_id,
                    "title": policy_title,
                    "scores": [],
                    "chunks": []
                }
            
            # 카테고리 매칭 가중치 적용
            category = metadata.get("category", "기타")
            category_weight = weights.get(category, 0.1)
            
            # 최종 점수 = 유사도 점수 * 카테고리 가중치
            final_score = similarity_score * (1 + category_weight)
            
            policy_scores[policy_id]["scores"].append(final_score)
            policy_scores[policy_id]["chunks"].append({
                "content": doc.page_content[:500],  # 처음 500자만
                "score": final_score,
                "metadata": metadata
            })
        
        # 정책별 평균 점수 계산 및 정렬
        recommendations = []
        for policy_id, data in policy_scores.items():
            avg_score = np.mean(data["scores"])
            
            # 상위 청크만 선택
            sorted_chunks = sorted(data["chunks"], key=lambda x: x["score"], reverse=True)[:3]
            
            recommendations.append(PolicyRecommendation(
                policy_id=data["policy_id"],
                title=data["title"],
                relevance_score=float(avg_score),
                summary="",  # 나중에 생성
                matched_chunks=sorted_chunks
            ))
        
        # 점수 기준 정렬
        recommendations.sort(key=lambda x: x.relevance_score, reverse=True)
        
        # 상위 k개만 반환
        top_recommendations = recommendations[:top_k]
        
        # 각 정책에 대한 개인 맞춤 요약 생성
        for rec in top_recommendations:
            chunks_text = "\n\n".join([chunk["content"] for chunk in rec.matched_chunks])
            rec.summary = self._generate_personalized_summary(
                chunks_text, 
                user_profile
            )
        
        return top_recommendations
    
    def _generate_summary(self, document_chunks: str) -> str:
        """
        문서 청크 기반 요약 생성
        
        Args:
            document_chunks: 문서 청크 텍스트
            
        Returns:
            str: 요약 텍스트
        """
        try:
            response = self.llm.invoke(
                self.summary_prompt.format_messages(document_chunks=document_chunks)
            )
            return response.content.strip()
        except Exception as e:
            print(f"요약 생성 에러: {e}")
            return "요약을 생성할 수 없습니다."
    
    def _generate_personalized_summary(
        self,
        document_chunks: str,
        user_profile: UserProfile
    ) -> str:
        """
        사용자 프로필 기반 개인 맞춤 요약 생성
        예: "교통요금 인상 시 서울 20대 직장인 기준 월 2.8만 원 증가 예상"
        
        Args:
            document_chunks: 문서 청크 텍스트
            user_profile: 사용자 프로필
            
        Returns:
            str: 개인 맞춤 요약 텍스트
        """
        try:
            # 사용자 프로필 문자열 생성
            profile_desc = []
            if user_profile.region:
                profile_desc.append(user_profile.region)
            if user_profile.age:
                profile_desc.append(f"{user_profile.age}대")
            if user_profile.gender:
                profile_desc.append(user_profile.gender)
            if user_profile.occupation:
                profile_desc.append(user_profile.occupation)
            elif user_profile.married:
                profile_desc.append("기혼자")
            
            # 배우자 정보 추가
            if user_profile.married and user_profile.spouse:
                if user_profile.spouse.age:
                    profile_desc.append(f"배우자{user_profile.spouse.age}대")
            
            # 자녀 정보 추가
            if user_profile.children_count > 0:
                profile_desc.append(f"자녀{user_profile.children_count}명")
            
            profile_str = " ".join(profile_desc) if profile_desc else "일반인"
            
            # 소득 정보 추가
            total_income = user_profile.monthly_income or 0
            if user_profile.married and user_profile.spouse:
                total_income += (user_profile.spouse.monthly_income or 0)
            if total_income > 0:
                profile_str += f" 월소득 {total_income}만원"
            
            personalized_prompt = ChatPromptTemplate.from_messages([
                ("system", """당신은 정책 안내 전문가입니다.
                사용자의 프로필 정보를 바탕으로 해당 정책이 사용자에게 미치는 영향을 구체적이고 개인화하여 설명해주세요.
                
                다음 형식을 따라 작성해주세요:
                - 구체적인 수치나 금액이 있으면 반드시 포함
                - 사용자의 프로필(지역, 나이, 직업 등)을 명시
                - 예상 효과나 변화를 구체적으로 설명
                
                예시:
                "교통요금 인상 시 서울 20대 직장인 기준 월 2.8만 원 증가 예상"
                "문화기본법 개정으로 교사나 공무원은 문화행정 평가 절차가 표준화될 전망"
                "건강보험료 조정으로 월 소득 300만 원 직장인은 월 1.5만 원 증가 예상"""),
                ("human", """정책 문서 내용:
{document_chunks}

사용자 프로필: {profile}

위 정책이 이 사용자에게 미치는 영향을 구체적으로 설명해주세요.
가능하면 수치나 금액, 구체적인 변화 내용을 포함해주세요.""")
            ])
            
            response = self.llm.invoke(
                personalized_prompt.format_messages(
                    document_chunks=document_chunks,
                    profile=profile_str
                )
            )
            return response.content.strip()
        except Exception as e:
            print(f"개인 맞춤 요약 생성 에러: {e}")
            return self._generate_summary(document_chunks)  # 폴백
    
    def generate_personalized_explanation(
        self,
        policy_info: Dict[str, Any],
        user_profile: UserProfile
    ) -> str:
        """
        사용자 프로필 기반 개인화된 설명 생성
        
        Args:
            policy_info: 정책 정보
            user_profile: 사용자 프로필
            
        Returns:
            str: 개인화된 설명
        """
        try:
            policy_str = json.dumps(policy_info, ensure_ascii=False, indent=2)
            profile_str = user_profile.model_dump_json(indent=2)
            
            response = self.llm(
                self.personalized_prompt.format_messages(
                    policy_info=policy_str,
                    user_profile=profile_str
                )
            )
            return response.content.strip()
        except Exception as e:
            print(f"개인화 설명 생성 에러: {e}")
            return "설명을 생성할 수 없습니다."
    
    def generate_personalized_analysis(
        self,
        policy_content: str,
        policy_title: str,
        user_profile: UserProfile,
        additional_inputs: Optional[Dict[str, Any]] = None
    ) -> PersonalizedPolicyAnalysis:
        """
        개인 맞춤 정책 분석 (요약 + 시각화 데이터)
        
        Args:
            policy_content: 정책 본문
            policy_title: 정책 제목
            user_profile: 사용자 프로필
            additional_inputs: 정책별 추가 입력 변수 (예: {"monthly_transport_fee": 50000, "annual_income": 4000})
            
        Returns:
            PersonalizedPolicyAnalysis: 개인 맞춤 분석 결과
        """
        try:
            # 추가 입력 변수가 있으면 프로필 문자열에 포함
            profile_context = ""
            if additional_inputs:
                inputs_desc = []
                for key, value in additional_inputs.items():
                    inputs_desc.append(f"{key}: {value}")
                profile_context = f"\n추가 입력 정보: {', '.join(inputs_desc)}"
            
            # 1. 기본 요약 생성
            summary = self._generate_summary(policy_content[:2000])
            
            # 2. 개인 맞춤 요약 생성 (추가 입력 포함)
            personalized_summary = self._generate_personalized_summary(
                policy_content[:2000],
                user_profile
            )
            
            # 추가 입력 정보를 개인 맞춤 요약에 반영
            if additional_inputs and profile_context:
                # 추가 입력을 반영한 더 구체적인 요약 재생성
                enhanced_summary_prompt = ChatPromptTemplate.from_messages([
                    ("system", """당신은 정책 안내 전문가입니다.
                    사용자의 프로필과 추가로 입력받은 정보를 바탕으로 정책 영향을 구체적으로 설명해주세요."""),
                    ("human", """정책 내용:
{policy_content}

사용자 프로필:
- 나이: {age}세
- 성별: {gender}
- 지역: {region}
- 직업: {occupation}
- 월소득: {income}만원
{additional_context}

위 정보를 바탕으로 이 정책이 사용자에게 미치는 영향을 구체적으로 설명해주세요.
추가 입력 정보를 반영하여 정확한 수치를 포함해주세요.""")
                ])
                
                try:
                    profile_str = f"{user_profile.age}세 {user_profile.gender or ''} {user_profile.region or ''}"
                    if user_profile.occupation:
                        profile_str += f" {user_profile.occupation}"
                    
                    response = self.llm.invoke(
                        enhanced_summary_prompt.format_messages(
                            policy_content=policy_content[:2000],
                            age=user_profile.age or "미상",
                            gender=user_profile.gender or "미상",
                            region=user_profile.region or "미상",
                            occupation=user_profile.occupation or "미상",
                            income=user_profile.monthly_income or 0,
                            additional_context=profile_context
                        )
                    )
                    enhanced_summary = response.content.strip()
                    if enhanced_summary:
                        personalized_summary = enhanced_summary
                except Exception as e:
                    print(f"추가 입력 반영 요약 생성 에러 (기본 요약 사용): {e}")
            
            # 3. 시각화용 데이터 추출 (LLM으로 구조화, 추가 입력 반영)
            profile_str = f"나이: {user_profile.age or '미상'}세, 성별: {user_profile.gender or '미상'}, 지역: {user_profile.region or '미상'}, 직업: {user_profile.occupation or '미상'}, 월소득: {user_profile.monthly_income or 0}만원"
            if additional_inputs:
                profile_str += f"\n추가 입력: {json.dumps(additional_inputs, ensure_ascii=False)}"
            
            visualization_prompt = ChatPromptTemplate.from_messages([
                ("system", """당신은 정책 데이터 분석 전문가입니다.
                정책 문서와 사용자 프로필, 추가 입력 정보를 바탕으로 시각화에 필요한 데이터를 JSON 형식으로 추출해주세요.
                
                다음 정보를 추출해주세요:
                - 금액 변화 (월/년 단위)
                - 변화율/증감률
                - 영향받는 항목별 세부 내역
                - 비교 데이터 (현행 vs 개정)
                
                추가 입력 정보를 활용하여 정확한 수치를 계산해주세요.
                JSON 형식으로 응답해주세요."""),
                ("human", """정책 제목: {title}
                
정책 내용:
{content}

사용자 프로필:
{profile}

위 정보를 바탕으로 다음 형식의 JSON을 생성해주세요 (추가 입력 정보를 활용하여 정확한 수치 계산):
{{
  "impact_amount": {{
    "monthly": 숫자 (만원),
    "yearly": 숫자 (만원),
    "description": "설명"
  }},
  "change_rate": {{
    "percentage": 숫자 (%),
    "direction": "증가" 또는 "감소",
    "description": "설명"
  }},
  "breakdown": [
    {{
      "item": "항목명",
      "current": 숫자,
      "new": 숫자,
      "change": 숫자
    }}
  ],
  "comparison": {{
    "before": {{
      "value": 숫자,
      "description": "현행 상태"
    }},
    "after": {{
      "value": 숫자,
      "description": "개정 후 상태"
    }}
  }}
}}""")
            ])
            
            response = self.llm.invoke(
                visualization_prompt.format_messages(
                    title=policy_title,
                    content=policy_content[:2000],
                    profile=profile_str
                )
            )
            
            # JSON 파싱 시도
            try:
                visualization_data = json.loads(response.content)
            except:
                # 파싱 실패 시 기본 구조
                visualization_data = {
                    "impact_amount": {
                        "monthly": 0,
                        "yearly": 0,
                        "description": "계산 중"
                    },
                    "change_rate": {
                        "percentage": 0,
                        "direction": "변화 없음",
                        "description": "계산 중"
                    },
                    "breakdown": [],
                    "comparison": {
                        "before": {"value": 0, "description": "현행"},
                        "after": {"value": 0, "description": "개정"}
                    }
                }
            
            # 4. 주요 지표 추출
            key_metrics = {
                "monthly_impact": visualization_data.get("impact_amount", {}).get("monthly", 0),
                "yearly_impact": visualization_data.get("impact_amount", {}).get("yearly", 0),
                "change_percentage": visualization_data.get("change_rate", {}).get("percentage", 0),
                "direction": visualization_data.get("change_rate", {}).get("direction", "변화 없음")
            }
            
            return PersonalizedPolicyAnalysis(
                policy_id="",  # 호출자가 설정
                title=policy_title,
                summary=summary,
                personalized_summary=personalized_summary,
                impact_data=visualization_data,
                key_metrics=key_metrics,
                comparison=visualization_data.get("comparison", {})
            )
            
        except Exception as e:
            print(f"개인 맞춤 분석 생성 에러: {e}")
            import traceback
            traceback.print_exc()
            # 에러 발생 시 기본 구조 반환
            return PersonalizedPolicyAnalysis(
                policy_id="",
                title=policy_title,
                summary=summary if 'summary' in locals() else "요약 생성 실패",
                personalized_summary=personalized_summary if 'personalized_summary' in locals() else "개인 맞춤 요약 생성 실패",
                impact_data={},
                key_metrics={},
                comparison={}
            )
    
    def save_vector_store(self):
        """벡터 스토어를 파일에 저장"""
        if self.index is None:
            print("⚠️  벡터 스토어가 비어있어 저장을 건너뜁니다.")
            return
        
        if len(self.documents) == 0:
            print("⚠️  문서가 없어 벡터 스토어 저장을 건너뜁니다.")
            return
        
        index_path = self.vector_store_path / "faiss.index"
        docs_path = self.vector_store_path / "documents.pkl"
        metadata_path = self.vector_store_path / "metadata.pkl"
        
        try:
            # 디렉토리 확인 및 생성
            self.vector_store_path.mkdir(parents=True, exist_ok=True)
            
            # FAISS 인덱스 저장
            faiss.write_index(self.index, str(index_path))
            
            # 문서 및 메타데이터 저장
            with open(docs_path, 'wb') as f:
                pickle.dump(self.documents, f)
            
            with open(metadata_path, 'wb') as f:
                pickle.dump(self.metadata, f)
            
            print(f"✅ 벡터 스토어 저장 완료: {len(self.documents)}개 청크 ({self.vector_store_path})")
        except Exception as e:
            print(f"❌ 벡터 스토어 저장 오류: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def _load_vector_store(self):
        """저장된 벡터 스토어 로드"""
        index_path = self.vector_store_path / "faiss.index"
        docs_path = self.vector_store_path / "documents.pkl"
        metadata_path = self.vector_store_path / "metadata.pkl"
        
        if not index_path.exists():
            return
        
        try:
            # FAISS 인덱스 로드
            self.index = faiss.read_index(str(index_path))
            
            # 문서 및 메타데이터 로드
            with open(docs_path, 'rb') as f:
                self.documents = pickle.load(f)
            
            with open(metadata_path, 'rb') as f:
                self.metadata = pickle.load(f)
            
            print(f"벡터 스토어 로드 완료: {len(self.documents)}개 청크")
        except Exception as e:
            print(f"벡터 스토어 로드 에러: {e}")
            self.index = None
            self.documents = []
            self.metadata = []


# 유틸리티 함수
def create_rag_system(
    embeddings_model: str = "text-embedding-3-small",
    llm_model: str = "gpt-4",
    vector_store_path: str = "./vector_store"
) -> PolicyRAGSystem:
    """
    PolicyRAGSystem 인스턴스 생성 헬퍼 함수
    
    Args:
        embeddings_model: 임베딩 모델명
        llm_model: LLM 모델명
        vector_store_path: 벡터 스토어 경로
        
    Returns:
        PolicyRAGSystem: RAG 시스템 인스턴스
    """
    return PolicyRAGSystem(
        embeddings_model=embeddings_model,
        llm_model=llm_model,
        vector_store_path=vector_store_path
    )

