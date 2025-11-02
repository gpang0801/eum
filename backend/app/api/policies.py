from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.schemas.common import Policy, PolicyCreate
from app.services.policy_rag import PolicyRAGSystem, UserProfile, PolicyRecommendation, create_rag_system
from app.services.crawler import LawmakingCrawler
import os
import tempfile
import time
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# RAG 시스템 싱글톤 인스턴스
_rag_system: Optional[PolicyRAGSystem] = None

def get_rag_system() -> PolicyRAGSystem:
    """RAG 시스템 싱글톤 인스턴스 반환"""
    global _rag_system
    if _rag_system is None:
        try:
            _rag_system = create_rag_system()
            logger.info("RAG 시스템 초기화 완료")
        except Exception as e:
            logger.error(f"RAG 시스템 초기화 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            raise HTTPException(
                status_code=500,
                detail=f"RAG 시스템 초기화 실패: {str(e)}. OPENAI_API_KEY를 확인하세요."
            )
    return _rag_system

from app.models.policy import Policy as PolicyModel
from sqlalchemy import desc, asc
from datetime import datetime

@router.get("/", response_model=List[Policy])
async def get_policies(
    category: Optional[str] = None,
    sort: str = "recommended",  # "recommended" (추천순 우선, 기본값) 또는 "latest" (최신순)
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """
    입법예고안 목록 조회
    
    정렬 방식:
    - 추천순 우선 (recommended, 기본값): 
      → view_count DESC (1차 정렬: 조회수 높은 것부터)
      → announcement_date DESC (2차 정렬: 같으면 최신순)
      → 즉, 조회수가 많은 정책이 위에, 같으면 최신 정책이 위에
    
    - 최신순 (latest): 
      → announcement_date DESC (공고일 기준 내림차순)
      → 가장 최근에 공고된 정책부터 표시
    
    - 카테고리별 필터링, 페이지네이션 지원
    """
    try:
        query = db.query(PolicyModel)
        
        # 카테고리 필터링
        if category:
            query = query.filter(PolicyModel.category == category)
        
        # 정렬
        if sort == "recommended" or sort == "":
            # 추천순 우선: 조회수 높은 것부터, 같으면 최신순
            query = query.order_by(
                desc(PolicyModel.view_count),  # 1차: 조회수 높은 것
                desc(PolicyModel.announcement_date),  # 2차: 같으면 최신순
                desc(PolicyModel.id)
            )
        elif sort == "latest":
            # 최신순: 공고일 기준 내림차순 (가장 최근 것부터)
            query = query.order_by(desc(PolicyModel.announcement_date), desc(PolicyModel.id))
        else:
            # 기본값: 추천순 우선 (조회수 기준)
            query = query.order_by(
                desc(PolicyModel.view_count),
                desc(PolicyModel.announcement_date),
                desc(PolicyModel.id)
            )
        
        # 페이지네이션
        policies = query.offset(offset).limit(limit).all()
        
        return policies
    except Exception as e:
        logger.error(f"정책 목록 조회 에러: {e}")
        import traceback
        error_detail = traceback.format_exc()
        logger.error(f"에러 상세: {error_detail}")
        
        # DB 연결 실패 시 안내 메시지
        if "Connection refused" in str(e) or "5432" in str(e) or "3306" in str(e) or "Can't connect" in str(e):
            raise HTTPException(
                status_code=503,
                detail="데이터베이스 연결 실패. MariaDB/MySQL이 실행 중인지 확인하세요. (포트 3306)"
            )
        raise HTTPException(status_code=500, detail=f"정책 목록 조회 중 오류: {str(e)}")

@router.get("/{policy_id}", response_model=Policy)
async def get_policy(
    policy_id: str, 
    db: Session = Depends(get_db)
):
    """특정 정책 상세 조회 (요약 포함)"""
    policy = db.query(PolicyModel).filter(PolicyModel.policy_id == policy_id).first()
    
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    
    # 요약이 없으면 생성
    if not policy.summary and policy.content:
        try:
            from app.services.llm_chains import create_policy_chain
            chain = create_policy_chain()
            policy.summary = chain.summarize_policy(policy.content)
            db.commit()
        except Exception as e:
            print(f"요약 생성 에러: {e}")
    
    return policy

@router.post("/", response_model=Policy)
async def create_policy(policy: PolicyCreate, db: Session = Depends(get_db)):
    """새로운 정책 데이터 생성 (크롤러에서 사용)"""
    # 기존 정책 확인
    existing = db.query(PolicyModel).filter(PolicyModel.policy_id == policy.policy_id).first()
    if existing:
        # 업데이트
        for key, value in policy.dict().items():
            setattr(existing, key, value)
        existing.updated_at = datetime.now()
        db.commit()
        db.refresh(existing)
        return existing
    
    # 새로 생성
    db_policy = PolicyModel(**policy.dict())
    db.add(db_policy)
    db.commit()
    db.refresh(db_policy)
    return db_policy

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

# ==================== RAG 기반 추천 API ====================

class FamilyMemberRequest(BaseModel):
    """가족 구성원 요청 모델"""
    age: Optional[int] = None
    monthly_income: Optional[int] = None  # 월평균 소득 (만원)


class UserProfileRequest(BaseModel):
    """사용자 프로필 요청 모델"""
    tax_year: Optional[int] = None  # 세무 연도
    married: Optional[bool] = None  # 결혼 여부
    gender: Optional[str] = None  # 성별: "남", "여"
    military_service: Optional[str] = None  # 군복무: "유", "무", "복무중"
    dependents: Optional[int] = None  # 부양가족 수 (자녀 수)
    region: Optional[str] = None  # 거주 지역 (시/도)
    
    # 사용자 본인 정보
    age: Optional[int] = None  # 사용자 나이
    monthly_income: Optional[int] = None  # 사용자 월평균 소득 (만원)
    occupation: Optional[str] = None  # 직업
    
    # 배우자 정보
    spouse: Optional[FamilyMemberRequest] = None
    
    # 자녀 정보 (리스트로 N명)
    children: Optional[List[FamilyMemberRequest]] = None
    
    query: Optional[str] = None  # 추가 검색 쿼리


@router.post("/recommend", response_model=List[PolicyRecommendation])
async def recommend_policies(
    profile: UserProfileRequest,
    top_k: int = 5,
    rag_system: PolicyRAGSystem = Depends(get_rag_system)
):
    """
    사용자 프로필 기반 정책 추천
    나이, 성별, 군복무, 직업 등을 입력받아 가중치 기반으로 관련 정책 추천
    
    Args:
        profile: 사용자 프로필 정보
        top_k: 추천할 정책 개수
        
    Returns:
        List[PolicyRecommendation]: 추천 정책 리스트
    """
    try:
        # FamilyMember 변환
        spouse = None
        if profile.spouse:
            from app.services.policy_rag import FamilyMember
            spouse = FamilyMember(
                age=profile.spouse.age,
                monthly_income=profile.spouse.monthly_income
            )
        
        children_list = None
        if profile.children:
            from app.services.policy_rag import FamilyMember
            children_list = [
                FamilyMember(
                    age=child.age,
                    monthly_income=child.monthly_income
                )
                for child in profile.children
            ]
        
        user_profile = UserProfile(
            tax_year=profile.tax_year,
            married=profile.married,
            gender=profile.gender,
            military_service=profile.military_service,
            dependents=profile.dependents,
            region=profile.region,
            age=profile.age,
            monthly_income=profile.monthly_income,
            occupation=profile.occupation,
            spouse=spouse,
            children=children_list
        )
        
        recommendations = rag_system.recommend_policies(
            user_profile=user_profile,
            query=profile.query,
            top_k=top_k
        )
        
        return recommendations
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"추천 생성 중 오류 발생: {str(e)}")


@router.post("/upload-pdf")
async def upload_policy_pdf(
    file: UploadFile = File(...),
    policy_id: Optional[str] = None,
    policy_title: Optional[str] = None,
    rag_system: PolicyRAGSystem = Depends(get_rag_system)
):
    """
    입법예고안 PDF 업로드 및 벡터 스토어에 추가
    
    Args:
        file: PDF 파일
        policy_id: 정책 ID
        policy_title: 정책 제목
        
    Returns:
        dict: 업로드 결과
    """
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="PDF 파일만 업로드 가능합니다.")
    
    try:
        # 임시 파일로 저장
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        try:
            # RAG 시스템에 추가
            rag_system.add_pdf_to_store(
                pdf_path=tmp_path,
                policy_id=policy_id or file.filename,
                policy_title=policy_title or file.filename
            )
            
            # 벡터 스토어 저장
            rag_system.save_vector_store()
            
            return {
                "message": "PDF 업로드 및 벡터 스토어 구축 완료",
                "policy_id": policy_id or file.filename,
                "filename": file.filename
            }
        finally:
            # 임시 파일 삭제
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
                
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF 업로드 중 오류 발생: {str(e)}")


@router.get("/search")
async def search_policies(
    query: str,
    k: int = 5,
    rag_system: PolicyRAGSystem = Depends(get_rag_system)
):
    """
    유사도 기반 정책 검색
    
    Args:
        query: 검색 쿼리
        k: 반환할 결과 개수
        
    Returns:
        List: 검색 결과
    """
    try:
        results = rag_system.search_similar(query, k=k)
        
        formatted_results = []
        for doc, score, metadata in results:
            formatted_results.append({
                "content": doc.page_content[:500] if hasattr(doc, 'page_content') else str(doc)[:500],  # 처음 500자만
                "score": float(score),
                "metadata": metadata if isinstance(metadata, dict) else {}
            })
        
        return formatted_results
        
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        logger.error(f"검색 에러: {error_detail}")
        # 개발 중에는 상세 에러 메시지 반환
        import os
        if os.getenv("DEBUG", "false").lower() == "true":
            raise HTTPException(status_code=500, detail=f"검색 중 오류 발생: {str(e)}\n\n{error_detail}")
        else:
            raise HTTPException(status_code=500, detail=f"검색 중 오류 발생: {str(e)}")


class CrawlRequest(BaseModel):
    """크롤링 요청 모델"""
    max_pages: Optional[int] = 10
    delay: Optional[float] = 0.5
    use_id_range: Optional[bool] = False
    start_id: Optional[int] = None
    end_id: Optional[int] = None
    target_count: Optional[int] = 129
    use_policy_id_list: Optional[bool] = False
    policy_id_list: Optional[List[str]] = None

@router.post("/crawl-and-index")
async def crawl_and_index_policies(
    request: CrawlRequest,
    db: Session = Depends(get_db),
    rag_system: PolicyRAGSystem = Depends(get_rag_system)
):
    """
    입법예고안 크롤링 및 자동 인덱싱
    모든 입법예고안 본문을 크롤링하여 RAG 벡터 스토어에 추가
    
    Args:
        max_pages: 최대 크롤링할 페이지 수
        delay: 요청 간 지연 시간 (초)
        
    Returns:
        dict: 크롤링 및 인덱싱 결과
    """
    crawler = LawmakingCrawler()
    
    try:
        print("입법예고안 크롤링 시작...")
        
        # request body에서 값 가져오기
        use_policy_id_list = request.use_policy_id_list or False
        policy_id_list = request.policy_id_list
        use_id_range = request.use_id_range or False
        start_id = request.start_id
        end_id = request.end_id
        target_count = request.target_count or 129
        delay = request.delay or 0.5
        max_pages = request.max_pages or 10
        
        policy_list = []
        
        # 정책 ID 목록 기반 크롤링 (특정 ID 목록이 제공된 경우)
        if use_policy_id_list and policy_id_list:
            print(f"정책 ID 목록 기반 크롤링 모드 사용: {len(policy_id_list)}개 ID")
            
            # 이미 DB에 있는 정책 ID 확인
            existing_policy_ids = set(
                p.policy_id for p in db.query(PolicyModel.policy_id).all()
            )
            print(f"이미 DB에 있는 정책: {len(existing_policy_ids)}개 (중복 건너뜀)")
            
            # ID 목록에서 상세 정보 크롤링
            valid_ids = []
            for i, policy_id_str in enumerate(policy_id_list, 1):
                # 이미 있으면 건너뜀
                if policy_id_str in existing_policy_ids:
                    if i % 20 == 0:
                        print(f"  [{i}/{len(policy_id_list)}] 이미 있음: {policy_id_str}")
                    continue
                
                try:
                    detail = crawler.get_policy_detail(policy_id_str)
                    
                    if detail and detail.get("content") and len(detail.get("content", "")) > 100:
                        detail["policy_id"] = policy_id_str
                        detail["view_count"] = 0  # 목록 크롤링 없으므로 조회수 0
                        valid_ids.append(detail)
                        
                        if len(valid_ids) <= 5:
                            print(f"  ✅ [{len(valid_ids)}] ID {policy_id_str}: {detail.get('title', 'N/A')[:50]}")
                        elif len(valid_ids) % 20 == 0:
                            print(f"  ✅ [{len(valid_ids)}/{len(policy_id_list)}] ID {policy_id_str}")
                    
                    time.sleep(delay)
                except Exception as e:
                    if i % 20 == 0:
                        print(f"  ⚠ 에러 (계속 진행): {str(e)[:50]}")
                    continue
            
            print(f"\n✅ {len(valid_ids)}개 정책 크롤링 완료")
            policy_list = valid_ids
        
        # 동적 크롤링: 최신 정책부터 자동으로 찾기 (기본 방식)
        elif not use_id_range and not use_policy_id_list:
            print("동적 크롤링 모드: 웹사이트 목록에서 최신 정책 ID 확인 후 범위 스캔")
            
            # 1단계: 웹사이트 목록에서 최신 ID 확인
            list_policies = crawler.get_policy_list(page=1, per_page=20)
            if list_policies:
                latest_ids = [int(p.get('policy_id')) for p in list_policies if p.get('policy_id', '').isdigit()]
                if latest_ids:
                    latest_id = max(latest_ids)
                    print(f"웹사이트 목록에서 발견한 최신 ID: {latest_id}")
                    
                    # 2단계: 최신 ID부터 역순으로 목표 개수까지 스캔
                    print(f"최신 ID({latest_id})부터 역순으로 {target_count}개 찾기...")
                    
                    existing_policy_ids = set(
                        p.policy_id for p in db.query(PolicyModel.policy_id).all()
                    )
                    print(f"이미 DB에 있는 정책: {len(existing_policy_ids)}개 (중복 건너뜀)")
                    
                    valid_ids = []
                    checked = 0
                    
                    # 충분히 넓은 범위 스캔 (최신 ID 기준)
                    scan_start = latest_id + 10  # 최신 ID보다 조금 더 넓게
                    scan_end = latest_id - 1000  # 충분히 뒤로
                    
                    print(f"스캔 범위: {scan_end} ~ {scan_start}")
                    print()
                    
                    for policy_id in range(scan_start, scan_end - 1, -1):
                        new_policies_count = len(valid_ids)
                        if target_count and new_policies_count >= target_count:
                            print(f"목표 개수({target_count}개) 도달!")
                            break
                        
                        policy_id_str = str(policy_id)
                        checked += 1
                        
                        # 이미 있으면 건너뜀
                        if policy_id_str in existing_policy_ids:
                            continue
                        
                        if checked % 50 == 0:
                            print(f"  검사: {checked}개, 발견: {len(valid_ids)}개/{target_count}")
                        
                        try:
                            detail = crawler.get_policy_detail(policy_id_str)
                            
                            if detail and detail.get("content") and len(detail.get("content", "")) > 100:
                                detail["policy_id"] = policy_id_str
                                detail["view_count"] = 0
                                valid_ids.append(detail)
                                
                                if len(valid_ids) <= 5:
                                    print(f"  ✅ [{len(valid_ids)}] ID {policy_id_str}: {detail.get('title', 'N/A')[:50]}")
                                elif len(valid_ids) % 20 == 0:
                                    print(f"  ✅ [{len(valid_ids)}/{target_count}] ID {policy_id_str}")
                            
                            time.sleep(delay)
                        except Exception as e:
                            if checked % 50 == 0:
                                print(f"  ⚠ 에러: {str(e)[:50]}")
                            continue
                    
                    print(f"\n✅ {len(valid_ids)}개 정책 발견")
                    policy_list = valid_ids
                else:
                    print("⚠️  목록에서 ID를 찾을 수 없습니다.")
                    policy_list = []
            else:
                print("⚠️  목록 페이지를 가져올 수 없습니다.")
                policy_list = []
        
        # ID 범위 기반 크롤링 (페이징이 작동하지 않을 때 사용)
        elif use_id_range:
            print("ID 범위 기반 크롤링 모드 사용")
            
            # 이미 DB에 있는 정책 ID 조회 (중복 방지)
            existing_policy_ids = set(
                p.policy_id for p in db.query(PolicyModel.policy_id).all()
            )
            print(f"이미 DB에 있는 정책: {len(existing_policy_ids)}개 (중복 건너뜀)")
            
            # 기본값 설정
            if not end_id:
                # 현재 DB에서 최신 ID 찾기
                existing = db.query(PolicyModel).order_by(desc(PolicyModel.policy_id)).first()
                if existing and existing.policy_id.isdigit():
                    end_id = int(existing.policy_id) + 10  # 최신 ID 기준
                else:
                    end_id = 84600  # 기본값 (더 넓은 범위)
            
            if not start_id:
                start_id = 84000  # 충분히 넓은 범위
            
            print(f"ID 범위: {start_id} ~ {end_id} (목표: {target_count}개)")
            
            # 역순으로 스캔 (최신 것부터)
            valid_ids = []
            checked = 0
            
            # 목표 개수까지 계속 스캔 (이미 DB에 있는 것 제외)
            for policy_id in range(end_id, start_id - 1, -1):
                policy_id_str = str(policy_id)
                checked += 1
                
                # 목표 개수 확인 (이미 DB에 있는 것은 제외하고 계산)
                new_policies_count = len(valid_ids)  # 새로 찾은 정책 수
                if target_count and new_policies_count >= target_count:
                    print(f"목표 개수({target_count}개) 도달! (새로 발견: {new_policies_count}개)")
                    break
                
                if checked % 50 == 0:
                    print(f"  검사: {checked}개, 새로 발견: {len(valid_ids)}개 (목표: {target_count or '전체'}개)")
                
                try:
                    # 이미 DB에 있으면 건너뜀 (중복 방지)
                    if policy_id_str in existing_policy_ids:
                        continue
                    
                    detail = crawler.get_policy_detail(policy_id_str)
                    
                    if detail and detail.get("content") and len(detail.get("content", "")) > 100:
                        # 상세 정보를 모두 저장 (나중에 재크롤링하지 않음)
                        detail["policy_id"] = policy_id_str
                        detail["view_count"] = 0  # ID 범위 크롤링 시 조회수는 나중에 업데이트
                        valid_ids.append(detail)
                        if len(valid_ids) <= 5:
                            print(f"  ✅ [{len(valid_ids)}] ID {policy_id_str}: {detail.get('title', 'N/A')[:50]}")
                        elif len(valid_ids) % 20 == 0:
                            print(f"  ✅ [{len(valid_ids)}/{target_count or '전체'}] ID {policy_id_str}")
                    
                    time.sleep(delay)
                    
                except Exception as e:
                    if checked % 50 == 0:
                        print(f"  ⚠ 에러 (계속 진행): {str(e)[:50]}")
                    continue
            
            print(f"\n✅ {len(valid_ids)}개 유효한 정책 ID 발견")
            policy_list = valid_ids
            
        else:
            # 기존 방식: 목록 페이지 크롤링 (페이징 시도)
            print("목록 페이지 기반 크롤링 모드 사용")
            
            page = 1
            seen_ids = set()
            
            while True:
                if max_pages and page > max_pages:
                    break
                    
                print(f"목록 페이지 {page} 크롤링 중...")
                page_policies = crawler.get_policy_list(page=page, per_page=100)
                
                if not page_policies:
                    print(f"페이지 {page}에서 더 이상 데이터가 없습니다.")
                    break
                
                # 중복 제거
                new_policies = []
                for p in page_policies:
                    policy_id = p.get("policy_id") or p.get("id")
                    if policy_id and policy_id not in seen_ids:
                        seen_ids.add(policy_id)
                        new_policies.append(p)
                
                if not new_policies:
                    print(f"페이지 {page}에서 새로운 정책이 없습니다.")
                    break
                
                policy_list.extend(new_policies)
                print(f"  → {len(new_policies)}개 신규 정책 발견 (총 {len(policy_list)}개)")
                
                # 너무 많은 요청 방지를 위한 지연
                time.sleep(delay)
                page += 1
                
                # 무한 루프 방지 (최대 50페이지)
                if page > 50:
                    print("최대 페이지 수(50)에 도달했습니다.")
                    break
        
        if not policy_list:
            return {
                "message": "크롤링할 정책이 없습니다.",
                "crawled_count": 0,
                "indexed_count": 0
            }
        
        # 크롤링된 정책들을 본문 정보까지 가져온 후 announcement_date 기준으로 정렬
        policies_with_details = []
        
        print(f"총 {len(policy_list)}개 정책 목록 수집. 본문 크롤링 시작...")
        
        # 먼저 모든 정책의 본문 크롤링
        for i, policy_item in enumerate(policy_list, 1):
            try:
                # ID 범위 기반 크롤링인 경우 이미 상세 정보를 가져왔으므로 재사용
                if use_id_range and policy_item.get("content"):
                    print(f"[{i}/{len(policy_list)}] 정책 정보 사용 (이미 크롤링됨): {policy_item.get('policy_id', 'N/A')}")
                    policy_detail = policy_item
                else:
                    og_lm_pp_seq = policy_item.get("ogLmPpSeq", policy_item.get("id", policy_item.get("policy_id", "")))
                    
                    if not og_lm_pp_seq:
                        continue
                    
                    print(f"[{i}/{len(policy_list)}] 정책 크롤링 중: {og_lm_pp_seq}")
                    
                    # 정책 상세 정보 크롤링
                    policy_detail = crawler.get_policy_detail(str(og_lm_pp_seq))
                    
                    # 목록에서 가져온 조회수 정보 병합
                    if policy_detail and policy_item.get("view_count") is not None:
                        policy_detail["view_count"] = policy_item.get("view_count", 0)
                
                if policy_detail and policy_detail.get("content"):
                    policies_with_details.append(policy_detail)
                    if delay > 0:
                        time.sleep(delay)
            except Exception as e:
                print(f"크롤링 에러 (건너뜀): {e}")
                continue
        
        # announcement_date 기준으로 정렬 (최신순)
        from datetime import datetime as dt
        def get_date_for_sort(policy):
            ann_date = policy.get("announcement_date")
            if isinstance(ann_date, str):
                try:
                    return dt.strptime(ann_date, "%Y-%m-%d").date()
                except:
                    return dt.now().date()
            elif ann_date:
                return ann_date
            return dt.now().date()
        
        policies_with_details.sort(key=get_date_for_sort, reverse=True)  # 최신순 정렬
        
        print(f"✅ 총 {len(policies_with_details)}개 정책 크롤링 완료. 최신순 정렬됨.")
        print(f"   가장 최근 정책: {policies_with_details[0].get('title', 'N/A')[:50] if policies_with_details else 'N/A'}")
        print(f"   공고일: {policies_with_details[0].get('announcement_date', 'N/A') if policies_with_details else 'N/A'}")
        
        # 각 정책의 본문 크롤링 및 인덱싱 (이미 크롤링 완료)
        indexed_count = 0
        crawled_count = 0
        
        for i, policy_detail in enumerate(policies_with_details, 1):
            try:
                # 정책 ID 정보 추출
                policy_id = policy_detail.get("policy_id", "")
                
                if not policy_id:
                    print(f"[{i}/{len(policies_with_details)}] 정책 ID 없음, 건너뜀")
                    continue
                
                print(f"[{i}/{len(policies_with_details)}] 정책 저장 및 인덱싱: {policy_id}")
                
                if not policy_detail or not policy_detail.get("content"):
                    print(f"본문이 없음, 건너뜀")
                    continue
                
                # DB에 저장 또는 업데이트
                try:
                    from app.schemas.common import PolicyCreate
                    from datetime import datetime as dt
                    
                    # 날짜 파싱
                    ann_date = policy_detail.get("announcement_date")
                    if isinstance(ann_date, str):
                        try:
                            ann_date = dt.strptime(ann_date, "%Y-%m-%d").date()
                        except:
                            ann_date = dt.now().date()
                    
                    comm_date = policy_detail.get("comment_deadline")
                    if isinstance(comm_date, str):
                        try:
                            comm_date = dt.strptime(comm_date, "%Y-%m-%d").date()
                        except:
                            comm_date = dt.now().date()
                    
                    # PolicyCreate 스키마 생성
                    policy_data = PolicyCreate(
                        policy_id=policy_detail.get("policy_id", policy_id),
                        title=policy_detail.get("title", "제목 없음"),
                        department=policy_detail.get("department", ""),
                        category=policy_detail.get("category", "기타"),
                        announcement_date=ann_date,
                        comment_deadline=comm_date,
                        content=policy_detail.get("content", ""),
                        raw_data=policy_detail.get("raw_data", {})
                    )
                    
                    # DB에 저장 (중복 체크)
                    existing_before = db.query(PolicyModel).filter(PolicyModel.policy_id == policy_id).first()
                    db_policy = await create_policy(policy_data, db)
                    
                    # 새로 추가된 경우에만 카운트 증가
                    if not existing_before:
                        crawled_count += 1
                    else:
                        print(f"  ↻ 업데이트됨 (이미 존재): {policy_id}")
                    
                    # 조회수 업데이트 (크롤링된 값이 있는 경우)
                    if db_policy and "view_count" in policy_detail:
                        db_policy.view_count = policy_detail.get("view_count", 0)
                        db.commit()
                    
                    # 요약 자동 생성 (본문이 있는 경우)
                    if db_policy and db_policy.content and not db_policy.summary:
                        try:
                            from app.services.llm_chains import create_policy_chain
                            chain = create_policy_chain(model_name="gpt-3.5-turbo")  # 빠른 모델 사용
                            summary = chain.summarize_policy(db_policy.content[:3000])
                            if summary and summary != "요약을 생성할 수 없습니다.":
                                db_policy.summary = summary
                                db.commit()
                                print(f"  ✓ 요약 생성 완료: {db_policy.title[:30]}...")
                            else:
                                print(f"  ⚠ 요약 생성 실패 (응답 없음)")
                        except Exception as e:
                            print(f"  ⚠ 요약 생성 실패: {e}")
                            import traceback
                            logger.error(f"요약 생성 상세 에러: {traceback.format_exc()}")
                    
                except Exception as e:
                    print(f"DB 저장 에러 (건너뜀): {e}")
                
                # RAG 시스템에 추가
                try:
                    rag_system.add_text_to_store(
                        text=policy_detail["content"],
                        policy_id=policy_detail.get("policy_id", policy_id),
                        policy_title=policy_detail.get("title", "제목 없음"),
                        additional_metadata={
                            "category": policy_detail.get("category", ""),
                            "department": policy_detail.get("department", ""),
                            "announcement_date": policy_detail.get("announcement_date", ""),
                            "comment_deadline": policy_detail.get("comment_deadline", ""),
                            "region": policy_detail.get("region", ""),
                        }
                    )
                    indexed_count += 1
                except Exception as e:
                    print(f"RAG 추가 에러 (건너뜀): {e}")
                
                # 주기적으로 벡터 스토어 저장
                if indexed_count % 10 == 0:
                    rag_system.save_vector_store()
                    print(f"중간 저장 완료: {indexed_count}개 정책 인덱싱")
                
                # 요청 간 지연
                if delay > 0:
                    time.sleep(delay)
                    
            except Exception as e:
                print(f"정책 처리 에러 (건너뜀): {e}")
                continue
        
        # 최종 저장
        rag_system.save_vector_store()
        
        return {
            "message": "크롤링 및 인덱싱 완료",
            "crawled_count": crawled_count,
            "indexed_count": indexed_count,
            "total_list_items": len(policy_list)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"크롤링 및 인덱싱 중 오류 발생: {str(e)}")


@router.get("/{policy_id}/required-inputs")
async def get_policy_required_inputs(
    policy_id: str,
    db: Session = Depends(get_db)
):
    """
    정책 시뮬레이션에 필요한 추가 입력 변수 추출
    LLM이 정책 본문을 분석하여 필요한 추가 입력 정보를 판단
    """
    try:
        # 정책 조회
        policy = db.query(PolicyModel).filter(PolicyModel.policy_id == policy_id).first()
        if not policy:
            raise HTTPException(status_code=404, detail="정책을 찾을 수 없습니다.")
        
        if not policy.content:
            raise HTTPException(status_code=400, detail="정책 본문이 없습니다.")
        
        # LLM으로 필요한 입력 변수 추출
        from app.services.llm_chains import create_policy_chain
        chain = create_policy_chain(model_name="gpt-4")
        
        required_inputs = chain.extract_required_inputs(
            policy_title=policy.title,
            policy_content=policy.content,
            policy_id=policy_id
        )
        
        # UI/UX 친화적인 응답 구성
        has_required_fields = len(required_inputs.required_fields) > 0
        
        return {
                "policy_id": policy_id,
                "requires_additional_inputs": has_required_fields,
                "required_fields": [
                    {
                        "field_name": field.field_name,
                        "field_label": field.field_label,
                        "field_type": field.field_type,
                        "description": field.description,
                        "required": field.required,
                        "unit": field.unit,
                        "example_value": field.example_value
                    }
                    for field in required_inputs.required_fields
                ],
                "reason": required_inputs.reason,
                "message": required_inputs.reason if not has_required_fields else f"이 정책의 시뮬레이션을 위해 {len(required_inputs.required_fields)}개의 추가 정보가 필요합니다."
            }
        
    except Exception as e:
        logger.error(f"필요한 입력 변수 추출 에러: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"입력 변수 추출 중 오류: {str(e)}")


@router.get("/{policy_id}/personalized")
async def get_personalized_policy(
    policy_id: str,
    age: Optional[int] = None,
    gender: Optional[str] = None,
    occupation: Optional[str] = None,
    region: Optional[str] = None,
    monthly_income: Optional[int] = None,
    married: Optional[bool] = None,
    military_service: Optional[str] = None,
    dependents: Optional[int] = None,
    db: Session = Depends(get_db),
    rag_system: PolicyRAGSystem = Depends(get_rag_system)
):
    """
    정책 상세 정보 + 개인 맞춤 설명 + 시각화 데이터
    사용자 정보를 입력하면 개인에게 와닿는 설명과 시각화 데이터 제공
    """
    # 정책 조회
    policy = db.query(PolicyModel).filter(PolicyModel.policy_id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    
    # 사용자 프로필 생성
    from app.services.policy_rag import UserProfile, FamilyMember
    
    user_profile = UserProfile(
        age=age,
        gender=gender,
        occupation=occupation,
        region=region,
        monthly_income=monthly_income,
        married=married,
        military_service=military_service,
        dependents=dependents
    )
    
    # 개인 맞춤 분석 생성 (요약 + 시각화 데이터)
    if policy.content:
        try:
            analysis = rag_system.generate_personalized_analysis(
                policy_content=policy.content,
                policy_title=policy.title,
                user_profile=user_profile
            )
            analysis.policy_id = policy_id
            
            return {
                "id": policy.id,
                "policy_id": policy.policy_id,
                "title": policy.title,
                "department": policy.department,
                "category": policy.category,
                "announcement_date": policy.announcement_date.isoformat() if policy.announcement_date else None,
                "comment_deadline": policy.comment_deadline.isoformat() if policy.comment_deadline else None,
                "content": policy.content,
                "summary": analysis.summary,  # 기본 요약
                "personalized_summary": analysis.personalized_summary,  # 개인 맞춤 요약
                "visualization_data": analysis.impact_data,  # 시각화용 데이터
                "key_metrics": analysis.key_metrics,  # 주요 지표
                "comparison": analysis.comparison,  # 비교 데이터
                "user_profile": user_profile.model_dump(),
                "support_count": policy.support_count,
                "oppose_count": policy.oppose_count
            }
        except Exception as e:
            print(f"개인 맞춤 분석 생성 에러: {e}")
            import traceback
            traceback.print_exc()
            # 에러 발생 시 기본 요약만 반환
            personalized_summary = rag_system._generate_personalized_summary(
                policy.content[:2000],
                user_profile
            ) if policy.content else policy.summary or ""
            
            return {
                **{k: v for k, v in policy.__dict__.items() if not k.startswith('_')},
                "personalized_summary": personalized_summary,
                "visualization_data": {},
                "key_metrics": {},
                "comparison": {},
                "user_profile": user_profile.model_dump() if user_profile else None
            }
    else:
        # 본문이 없는 경우
        return {
            **{k: v for k, v in policy.__dict__.items() if not k.startswith('_')},
            "summary": policy.summary,
            "personalized_summary": policy.summary or "본문이 없어 개인 맞춤 분석을 할 수 없습니다.",
            "visualization_data": {},
            "key_metrics": {},
            "comparison": {},
            "user_profile": user_profile.model_dump() if user_profile else None
        }
