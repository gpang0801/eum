"""
입법예고안 크롤러
lawmaking.go.kr에서 입법예고안 본문 텍스트를 HTML 크롤링으로 수집
"""
import requests
from typing import Dict, Optional, List
from datetime import datetime
import json
import time
from bs4 import BeautifulSoup
import re

class LawmakingCrawler:
    """
    입법예고안 HTML 크롤러
    https://www.lawmaking.go.kr에서 입법예고안 본문 텍스트 추출
    """
    BASE_URL = "https://www.lawmaking.go.kr"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
        })
    
    def get_policy_detail(self, policy_id: str) -> Dict:
        """
        특정 입법예고안 상세 정보 조회 (HTML 크롤링)
        
        Args:
            policy_id: 입법예고안 ID (예: "84242", "84224" 등)
            
        Returns:
            Dict: 입법예고안 상세 정보
        """
        # 입법예고안 상세 페이지 URL
        url = f"{self.BASE_URL}/gcom/ogLmPp/{policy_id}"
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 제목 추출 (document.title에서 추출하는 것이 가장 정확)
            title = ""
            
            # 1순위: document.title에서 추출 (가장 정확)
            scripts = soup.find_all('script')
            for script in scripts:
                script_text = script.string or ""
                if 'document.title' in script_text and '입법예고' in script_text:
                    # "입법예고 본문 보기 < ... < 제목 입법예고 < ..." 형식 파싱
                    patterns = [
                        r'입법예고 본문 보기 < .*? < (.*?) 입법예고',
                        r'입법예고 본문 보기 < (.*?) 입법예고',
                    ]
                    for pattern in patterns:
                        match = re.search(pattern, script_text)
                        if match:
                            extracted_title = match.group(1).strip()
                            if len(extracted_title) > 10 and '국민참여입법센터' not in extracted_title:
                                title = extracted_title
                                break
                    if title:
                        break
            
            # 2순위: detailContent 내부 확인
            detail_content = soup.find('div', class_='detailContent')
            if not title or len(title) < 10:
                if detail_content:
                    strong_tag = detail_content.find('strong')
                    if strong_tag:
                        strong_text = strong_tag.get_text(strip=True)
                        if len(strong_text) > 10:
                            title = strong_text
            
            # 3순위: title 태그
            if not title or len(title) < 10:
                title_tag = soup.find('title')
                if title_tag:
                    title_text = title_tag.get_text(strip=True)
                    if '<' in title_text:
                        parts = title_text.split('<')
                        for part in reversed(parts):
                            part = part.strip()
                            if len(part) > 20 and '입법예고' in part and '국민참여입법센터' not in part:
                                # "제목 입법예고" 형식에서 제목만 추출
                                if ' 입법예고' in part:
                                    title = part.replace(' 입법예고', '').strip()
                                else:
                                    title = part
                                break
            
            # 부서 추출
            department = ""
            # detailContent에서 소관부처 찾기
            if detail_content:
                dept_keywords = ['소관부처', '소관', '제안부처', '법제처', '부서']
                dept_text = detail_content.get_text()
                for keyword in dept_keywords:
                    if keyword in dept_text:
                        # 키워드 주변 텍스트 추출
                        idx = dept_text.find(keyword)
                        if idx >= 0:
                            # 다음 줄이나 콜론 뒤의 텍스트 추출
                            after_keyword = dept_text[idx:idx+100]
                            lines = after_keyword.split('\n')
                            for line in lines[1:3]:
                                line = line.strip()
                                if line and len(line) < 50 and '전화' not in line and '팩스' not in line:
                                    department = line
                                    break
                            if department:
                                break
            
            # 본문 추출 (가장 중요한 부분)
            content = ""
            
            # 먼저 모든 스크립트, 스타일, 불필요한 요소 제거
            for tag in soup.find_all(['script', 'style', 'nav', 'header', 'footer']):
                tag.decompose()
            
            # 본문이 있는 일반적인 위치들 확인 (우선순위 순)
            # 실제 사이트에서 확인된 detailContent 클래스를 최우선으로
            content_selectors = [
                '.detailContent',  # 실제 사이트에서 확인된 본문 클래스
                'div.detailContent',
                'table',  # 법령안 내용이 table에 있을 가능성
                'div.view-content', 'div.content-body', 'div.article-body',
                'div[class*="detail"]', 'div[class*="view"]', 'div[class*="content"]',
                '.view-content', '.content-body', '.article-body',
                '.content', '.main-content', '.body', '.article',
                '#content', '#main-content', '#body',
                'section', 'article'
            ]
            
            # 가장 긴 텍스트를 가진 요소 찾기 (더 정확한 방법)
            best_content = ""
            best_length = 0
            
            # table 우선 확인 (법령안은 보통 table에 있음)
            tables = soup.find_all('table')
            for table in tables:
                # table 내부 불필요한 요소 제거
                for tag in table.find_all(['script', 'style', 'button']):
                    tag.decompose()
                table_text = table.get_text(separator='\n', strip=True)
                cleaned = self._clean_content(table_text)
                if len(cleaned) > best_length:
                    best_content = cleaned
                    best_length = len(cleaned)
            
            # div에서도 찾기
            for selector in content_selectors:
                if selector == 'table':
                    continue  # 이미 확인함
                try:
                    content_elem = soup.select_one(selector)
                    if content_elem:
                        # 불필요한 요소 제거
                        for tag in content_elem.find_all(['script', 'style', 'button', 'nav', 'header', 'footer']):
                            tag.decompose()
                        elem_text = content_elem.get_text(separator='\n', strip=True)
                        cleaned = self._clean_content(elem_text)
                        if len(cleaned) > best_length:
                            best_content = cleaned
                            best_length = len(cleaned)
                except:
                    continue
            
            if best_content and best_length > 200:
                content = best_content
            
            # 본문을 찾지 못한 경우 containerWrap에서 추출
            if not content or len(content) < 200:
                container = soup.find('div', id='containerWrap') or soup.find('div', class_='containerWrap')
                if container:
                    # containerWrap 내부에서 가장 긴 텍스트를 가진 div 찾기
                    divs = container.find_all('div')
                    for div in divs:
                        # 불필요한 요소 제거
                        for tag in div.find_all(['script', 'style', 'button', 'nav', 'header', 'footer', 'a[href*="#"]']):
                            tag.decompose()
                        div_text = div.get_text(separator='\n', strip=True)
                        cleaned = self._clean_content(div_text)
                        # 핵심 키워드가 있거나 충분히 긴 경우
                        if len(cleaned) > best_length and (
                            len(cleaned) > 500 or 
                            any(kw in cleaned for kw in ['제정', '개정', '법령', '규칙', '시행'])
                        ):
                            best_content = cleaned
                            best_length = len(cleaned)
                    
                    if best_content and best_length > 300:
                        content = best_content
            
            # 마지막 수단: body에서 추출
            if not content or len(content) < 200:
                body = soup.find('body')
                if body:
                    # 모든 불필요한 요소 제거
                    for tag in body.find_all(['script', 'style', 'nav', 'header', 'footer', 'button', 'iframe']):
                        tag.decompose()
                    content = body.get_text(separator='\n', strip=True)
                    content = self._clean_content(content)
            
            # 날짜 추출
            announcement_date = None
            comment_deadline = None
            
            date_patterns = [
                r'(\d{4})[.\-/](\d{2})[.\-/](\d{2})',
                r'(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일'
            ]
            
            text = soup.get_text()
            for pattern in date_patterns:
                dates = re.findall(pattern, text)
                if dates:
                    try:
                        date_str = '-'.join(dates[0])
                        announcement_date = self._parse_date(date_str)
                    except:
                        pass
            
            # 카테고리 추출 (있는 경우)
            category = ""
            category_keywords = ['교통', '교육', '보건', '복지', '세금', '주거', '노동', '환경']
            for keyword in category_keywords:
                if keyword in content or keyword in title:
                    category = keyword
                    break
            
            normalized = {
                "policy_id": policy_id,
                "title": title,
                "department": department,
                "content": content,
                "announcement_date": announcement_date,
                "comment_deadline": comment_deadline,
                "category": category if category else "기타",
                "raw_html": response.text[:1000]  # 디버깅용
            }
            
            return normalized
                
        except requests.exceptions.RequestException as e:
            print(f"상세 조회 에러: {e}")
            return {}
        except Exception as e:
            print(f"상세 크롤링 에러: {e}")
            import traceback
            traceback.print_exc()
            return {}
    
    def get_policy_list(self, page: int = 1, per_page: int = 20, category: Optional[str] = None) -> List[Dict]:
        """
        입법예고안 목록 조회 (HTML 크롤링)
        
        Args:
            page: 페이지 번호
            per_page: 페이지당 항목 수
            category: 카테고리 필터 ("부처입법", "국회입법" 등, 선택사항)
            
        Returns:
            List[Dict]: 입법예고안 목록 (각 항목에 policy_id 포함)
        """
        # 목록 페이지 URL 시도
        possible_urls = [
            f"{self.BASE_URL}/gcom/ogLmPp/list",
            f"{self.BASE_URL}/lmSts/govLm",  # 정부 입법
        ]
        
        # 카테고리 필터가 있으면 파라미터 추가
        request_params = {}
        if category:
            request_params['ogLmPpSe'] = category  # 부처입법 필터 시도
        
        for url in possible_urls:
            try:
                # 페이지 번호 추가
                if page > 1:
                    request_params["pageNo"] = page
                    request_params["page"] = page
                
                response = self.session.get(url, params=request_params, timeout=10)
                
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # 테이블에서 데이터 추출 (더 정확한 방법)
                    tables = soup.find_all('table')
                    policies = []
                    seen_ids = set()  # 중복 제거를 위한 set
                    
                    for table in tables:
                        rows = table.find_all('tr')
                        if not rows:
                            continue
                        
                        # 헤더 찾기
                        header_row = rows[0]
                        headers = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]
                        
                        # 컬럼 인덱스 찾기
                        try:
                            title_idx = headers.index('법령 제명') if '법령 제명' in headers else -1
                            view_idx = headers.index('조회수') if '조회수' in headers else -1
                        except:
                            continue
                        
                        # 데이터 행 처리
                        for row in rows[1:]:
                            if len(policies) >= per_page:
                                break
                                
                            cells = row.find_all(['td', 'th'])
                            if len(cells) < max(title_idx, view_idx) + 1:
                                continue
                            
                            # 링크에서 ID 추출
                            link = row.find('a', href=re.compile(r'/gcom/ogLmPp/\d+'))
                            if not link:
                                continue
                            
                            href = link.get('href', '')
                            match = re.search(r'/gcom/ogLmPp/(\d+)', href)
                            if not match:
                                continue
                            
                            policy_id = match.group(1)
                            
                            # 중복 제거
                            if policy_id in seen_ids:
                                continue
                            seen_ids.add(policy_id)
                            
                            # 제목 추출
                            title = ""
                            if title_idx >= 0 and title_idx < len(cells):
                                title = cells[title_idx].get_text(strip=True)
                                # "입법예고일부" 같은 불필요한 텍스트 제거
                                title = re.sub(r'\s*입법예고\s*일부?\s*$', '', title).strip()
                            
                            # 제목이 없으면 링크 텍스트 사용
                            if not title or len(title) < 5:
                                title = link.get_text(strip=True)
                            
                            # 조회수 추출
                            view_count = 0
                            if view_idx >= 0 and view_idx < len(cells):
                                view_text = cells[view_idx].get_text(strip=True)
                                # 콤마 제거하고 숫자만 추출
                                view_text = re.sub(r'[^\d]', '', view_text)
                                try:
                                    view_count = int(view_text) if view_text else 0
                                except:
                                    view_count = 0
                            
                            # 제목이 여전히 없거나 너무 짧으면 스킵
                            if not title or len(title) < 5:
                                continue
                            
                            policies.append({
                                "policy_id": policy_id,
                                "id": policy_id,
                                "title": title,
                                "view_count": view_count,
                                "url": href if href.startswith('http') else f"{self.BASE_URL}{href}"
                            })
                        
                        if policies:
                            break  # 테이블에서 데이터를 찾았으면 종료
                    
                    # 테이블을 찾지 못한 경우 링크 기반 추출 (기존 방식)
                    if not policies:
                        links = soup.find_all('a', href=re.compile(r'/gcom/ogLmPp/\d+'))
                        
                        for link in links:
                            if len(policies) >= per_page:
                                break
                                
                            href = link.get('href', '')
                            match = re.search(r'/gcom/ogLmPp/(\d+)', href)
                            if match:
                                policy_id = match.group(1)
                                
                                if policy_id in seen_ids:
                                    continue
                                seen_ids.add(policy_id)
                                
                                title = link.get_text(strip=True)
                                if not title or len(title) < 5:
                                    parent = link.find_parent()
                                    if parent:
                                        title = parent.get_text(strip=True)[:100]
                                        title = title.replace('입법예고', '').strip()
                                
                                if not title or len(title) < 5:
                                    continue
                                
                                policies.append({
                                    "policy_id": policy_id,
                                    "id": policy_id,
                                    "title": title,
                                    "view_count": 0,  # 링크 기반 추출 시 조회수 없음
                                    "url": href if href.startswith('http') else f"{self.BASE_URL}{href}"
                                })
                    
                    if policies:
                        print(f"✅ 목록 조회 성공: {len(policies)}개 (고유 ID: {len(seen_ids)}개, URL: {url})")
                        return policies
                        
            except Exception as e:
                continue
        
        # 목록을 찾지 못한 경우 빈 리스트 반환
        print("⚠ 목록 페이지를 찾을 수 없습니다. 직접 상세 페이지 크롤링 필요.")
        return []
    
    def crawl_all_policies(
        self,
        max_pages: Optional[int] = None,
        delay: float = 0.5
    ) -> List[Dict]:
        """
        모든 입법예고안 크롤링
        
        Args:
            max_pages: 최대 페이지 수 (None이면 전체)
            delay: 요청 간 지연 시간 (초)
            
        Returns:
            List[Dict]: 크롤링된 모든 정책 데이터
        """
        all_policies = []
        page = 1
        
        while True:
            if max_pages and page > max_pages:
                break
            
            print(f"페이지 {page} 크롤링 중...")
            policies = self.get_policy_list(page=page, per_page=100)
            
            if not policies:
                print("더 이상 데이터가 없습니다.")
                break
            
            all_policies.extend(policies)
            print(f"총 {len(all_policies)}개 정책 ID 수집 완료")
            
            if delay > 0:
                time.sleep(delay)
            
            page += 1
        
        return all_policies
    
    def crawl_and_get_content(
        self,
        policy_ids: List[str],
        delay: float = 0.3
    ) -> List[Dict]:
        """
        정책 ID 목록을 받아서 각 정책의 본문까지 크롤링
        
        Args:
            policy_ids: 정책 ID 리스트 (예: ["84242", "84224", ...])
            delay: 요청 간 지연 시간 (초)
            
        Returns:
            List[Dict]: 본문을 포함한 정책 데이터
        """
        policies_with_content = []
        
        for i, policy_id in enumerate(policy_ids, 1):
            try:
                print(f"[{i}/{len(policy_ids)}] 정책 크롤링: {policy_id}")
                
                detail = self.get_policy_detail(policy_id)
                
                if detail and detail.get("content"):
                    if len(detail["content"]) > 100:  # 충분한 본문이 있는 경우만
                        policies_with_content.append(detail)
                        print(f"   ✅ 본문 추출 완료: {len(detail['content'])}자")
                    else:
                        print(f"   ⚠ 본문이 너무 짧음: {len(detail.get('content', ''))}자")
                else:
                    print(f"   ⚠ 본문 추출 실패")
                
                if delay > 0:
                    time.sleep(delay)
                    
            except Exception as e:
                print(f"정책 크롤링 에러 (건너뜀): {e}")
                continue
        
        return policies_with_content
    
    def _clean_content(self, content: str) -> str:
        """
        본문 텍스트 정리 (불필요한 부분 제거)
        
        Args:
            content: 원본 본문 텍스트
            
        Returns:
            str: 정리된 본문 텍스트
        """
        if not content:
            return ""
        
        lines = content.split('\n')
        cleaned_lines = []
        
        # 제거할 키워드들 (메타데이터 및 불필요한 텍스트)
        skip_keywords = [
            '화면크기', '축소', '확대', '초기화', '메인페이지 이동',
            '목록 보기', '의견제출', '입법의견', '조회수', '회',
            '(부처)입법예고', '(부처)행정예고', '(지방)입법예고',
            '테스트', 'CDATA', 'afterJQueryInit', 'gnbDepth',
            'document.title', 'function', '//]]>', '//<!',
            '입법예고 본문 보기',  # 헤더 텍스트
            '적용대상없음',  # 메타데이터
        ]
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 너무 짧은 라인 스킵
            if len(line) < 5:
                continue
            
            # 불필요한 키워드가 포함된 라인 스킵
            if any(keyword in line for keyword in skip_keywords):
                continue
            
            cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def _parse_date(self, date_str: str) -> Optional[str]:
        """
        날짜 문자열을 표준 형식으로 변환
        
        Args:
            date_str: 날짜 문자열
            
        Returns:
            Optional[str]: YYYY-MM-DD 형식의 날짜 문자열
        """
        if not date_str:
            return None
        
        date_formats = [
            "%Y-%m-%d",
            "%Y%m%d",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d %H:%M:%S"
        ]
        
        for fmt in date_formats:
            try:
                dt = datetime.strptime(date_str[:10], fmt[:8])
                return dt.strftime("%Y-%m-%d")
            except ValueError:
                continue
        
        return date_str[:10] if len(date_str) >= 10 else date_str


# 하위 호환성을 위한 별칭
MolegCrawler = LawmakingCrawler
