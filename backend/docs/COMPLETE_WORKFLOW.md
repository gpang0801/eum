# 전체 워크플로우 가이드

## 전체 플로우 개요

```
1. 크롤링 → DB 저장 → 자동 요약 생성
2. 정책 목록 조회 (최신순/추천순)
3. 정책 상세 조회 (요약 포함)
4. 사용자 정보 입력 → 개인 맞춤 분석 (요약 + 시각화 데이터)
```

## 1단계: 전체 크롤링 및 자동 요약

모든 입법예고안을 크롤링하고, 자동으로 요약을 생성합니다.

### API 호출
```bash
POST /api/policies/crawl-and-index
{
  "max_pages": 50,
  "delay": 0.5
}
```

### 내부 처리 과정

1. **크롤링**: 입법예고안 목록 → 각 정책 본문 크롤링
2. **DB 저장**: 정책 정보를 데이터베이스에 저장
3. **자동 요약 생성**: LLM으로 각 정책의 요약 자동 생성
   ```python
   # 크롤링 시 자동 실행
   chain = create_policy_chain(model_name="gpt-3.5-turbo")
   policy.summary = chain.summarize_policy(policy.content)
   ```
4. **RAG 인덱싱**: 벡터 스토어에 추가 (검색용)

### 결과
- ✅ 모든 입법예고안이 DB에 저장됨
- ✅ 각 정책에 요약이 자동 생성됨
- ✅ RAG 벡터 스토어 구축 완료

---

## 2단계: 정책 목록 조회

크롤링한 정책들을 최신순 또는 추천순으로 조회합니다.

### API 호출

**최신순:**
```bash
GET /api/policies/?sort=latest&limit=20
```

**추천순 (지지율 높은 순):**
```bash
GET /api/policies/?sort=recommended&limit=20
```

### 응답 예시
```json
[
  {
    "id": 1,
    "policy_id": "2024-001",
    "title": "교통요금 인상안",
    "summary": "지하철 기본요금을 1,250원에서 1,400원으로 인상합니다...",
    "announcement_date": "2024-01-15",
    "support_count": 150,
    "oppose_count": 30
  }
]
```

---

## 3단계: 정책 상세 조회

정책을 클릭하면 상세 정보와 요약을 볼 수 있습니다.

### API 호출
```bash
GET /api/policies/{policy_id}
```

### 응답 예시
```json
{
  "id": 1,
  "policy_id": "2024-001",
  "title": "교통요금 인상안",
  "content": "전체 본문 내용...",
  "summary": "지하철 기본요금을 1,250원에서 1,400원으로 인상합니다. 월 60회 이용 시 월 9천원 추가 지출이 예상됩니다.",
  "announcement_date": "2024-01-15",
  "comment_deadline": "2024-02-15"
}
```

---

## 4단계: 개인 맞춤 분석 (시각화 포함)

사용자 정보를 입력하면 개인에게 맞는 설명과 시각화 데이터를 제공합니다.

### API 호출
```bash
GET /api/policies/{policy_id}/personalized?age=25&gender=남&occupation=학생&region=서울&monthly_income=0
```

### 응답 구조
```json
{
  "id": 1,
  "policy_id": "2024-001",
  "title": "교통요금 인상안",
  "content": "전체 본문...",
  
  // 기본 요약
  "summary": "지하철 기본요금을 1,250원에서 1,400원으로 인상합니다...",
  
  // 개인 맞춤 요약
  "personalized_summary": "교통요금 인상 시 서울 25대 학생 기준 월 2.8만 원 증가 예상. 대학 통학생의 경우 등록금 외 추가 부담이 발생할 것으로 예상됩니다.",
  
  // 시각화 데이터
  "visualization_data": {
    "impact_amount": {
      "monthly": 2.8,
      "yearly": 33.6,
      "description": "월 평균 2.8만원 추가 지출 예상"
    },
    "change_rate": {
      "percentage": 12,
      "direction": "증가",
      "description": "12% 인상"
    },
    "breakdown": [
      {
        "item": "지하철 기본요금",
        "current": 1250,
        "new": 1400,
        "change": 150
      }
    ],
    "comparison": {
      "before": {
        "value": 1250,
        "description": "현행 기본요금"
      },
      "after": {
        "value": 1400,
        "description": "개정 후 기본요금"
      }
    }
  },
  
  // 주요 지표
  "key_metrics": {
    "monthly_impact": 2.8,
    "yearly_impact": 33.6,
    "change_percentage": 12,
    "direction": "증가"
  },
  
  // 비교 데이터
  "comparison": {
    "before": {"value": 1250, "description": "현행"},
    "after": {"value": 1400, "description": "개정 후"}
  },
  
  // 사용자 프로필
  "user_profile": {
    "age": 25,
    "gender": "남",
    "occupation": "학생",
    "region": "서울",
    "monthly_income": 0
  }
}
```

---

## 시각화 데이터 구조

### `visualization_data` 필드 설명

#### 1. `impact_amount` (영향 금액)
- `monthly`: 월 단위 영향 금액 (만원)
- `yearly`: 연 단위 영향 금액 (만원)
- `description`: 설명 텍스트

**사용 예시:**
```javascript
// 차트: 월/년 영향 금액 비교
<BarChart>
  <Bar data={visualization_data.impact_amount.monthly} />
  <Bar data={visualization_data.impact_amount.yearly} />
</BarChart>
```

#### 2. `change_rate` (변화율)
- `percentage`: 변화율 (%)
- `direction`: "증가" 또는 "감소"
- `description`: 설명 텍스트

**사용 예시:**
```javascript
// 게이지 차트: 변화율 표시
<GaugeChart 
  value={visualization_data.change_rate.percentage}
  direction={visualization_data.change_rate.direction}
/>
```

#### 3. `breakdown` (항목별 세부 내역)
배열 형태로 항목별 변화 상세 내역

**사용 예시:**
```javascript
// 테이블: 항목별 비교
<table>
  {visualization_data.breakdown.map(item => (
    <tr>
      <td>{item.item}</td>
      <td>{item.current} → {item.new}</td>
      <td>{item.change > 0 ? '+' : ''}{item.change}</td>
    </tr>
  ))}
</table>
```

#### 4. `comparison` (현행 vs 개정 비교)
- `before`: 현행 상태
- `after`: 개정 후 상태

**사용 예시:**
```javascript
// 비교 차트: Before/After
<ComparisonChart>
  <Before data={visualization_data.comparison.before} />
  <After data={visualization_data.comparison.after} />
</ComparisonChart>
```

---

## 프론트엔드 구현 예시

### React 컴포넌트 예시

```typescript
import { useState, useEffect } from 'react';
import { BarChart, LineChart } from 'recharts';

function PolicyDetailPage({ policyId }) {
  const [policyData, setPolicyData] = useState(null);
  const [userInfo, setUserInfo] = useState({
    age: 25,
    gender: '남',
    occupation: '학생',
    region: '서울'
  });

  useEffect(() => {
    // 개인 맞춤 분석 조회
    const params = new URLSearchParams(userInfo);
    fetch(`/api/policies/${policyId}/personalized?${params}`)
      .then(res => res.json())
      .then(data => setPolicyData(data));
  }, [policyId, userInfo]);

  if (!policyData) return <div>로딩중...</div>;

  return (
    <div>
      {/* 기본 요약 */}
      <section>
        <h2>정책 요약</h2>
        <p>{policyData.summary}</p>
      </section>

      {/* 개인 맞춤 요약 */}
      <section>
        <h2>내게 맞는 설명</h2>
        <p>{policyData.personalized_summary}</p>
      </section>

      {/* 시각화: 월/년 영향 금액 */}
      <section>
        <h3>영향 금액</h3>
        <BarChart data={[
          { name: '월', value: policyData.visualization_data.impact_amount.monthly },
          { name: '년', value: policyData.visualization_data.impact_amount.yearly }
        ]} />
      </section>

      {/* 시각화: 변화율 */}
      <section>
        <h3>변화율</h3>
        <div>
          {policyData.key_metrics.change_percentage}%
          ({policyData.key_metrics.direction})
        </div>
      </section>

      {/* 시각화: 항목별 세부 내역 */}
      <section>
        <h3>항목별 변화</h3>
        <table>
          {policyData.visualization_data.breakdown.map((item, idx) => (
            <tr key={idx}>
              <td>{item.item}</td>
              <td>{item.current}원</td>
              <td>→</td>
              <td>{item.new}원</td>
              <td>({item.change > 0 ? '+' : ''}{item.change}원)</td>
            </tr>
          ))}
        </table>
      </section>

      {/* 시각화: Before/After 비교 */}
      <section>
        <h3>현행 vs 개정</h3>
        <LineChart data={[
          { name: '현행', value: policyData.comparison.before.value },
          { name: '개정', value: policyData.comparison.after.value }
        ]} />
      </section>
    </div>
  );
}
```

---

## 전체 플로우 요약

```
[크롤링 시작]
  ↓
[정책 본문 크롤링]
  ↓
[DB 저장]
  ↓
[자동 요약 생성] ← LLM 사용
  ↓
[RAG 벡터 스토어 추가]
  ↓
[완료]

[사용자 접속]
  ↓
[정책 목록 조회] (최신순/추천순)
  ↓
[정책 선택]
  ↓
[정책 상세 조회] (요약 포함)
  ↓
[사용자 정보 입력]
  ↓
[개인 맞춤 분석] ← LLM으로 요약 + 시각화 데이터 생성
  ↓
[화면에 표시]
  - 개인 맞춤 요약
  - 시각화 차트
  - 비교 데이터
```

---

## 주요 기능

1. ✅ **전체 크롤링**: 모든 입법예고안 자동 수집
2. ✅ **자동 요약**: 크롤링 시 LLM으로 요약 자동 생성
3. ✅ **최신순/추천순**: 정렬 옵션 제공
4. ✅ **개인 맞춤 요약**: 사용자 프로필 기반 설명
5. ✅ **시각화 데이터**: 차트/그래프용 구조화된 데이터 제공
6. ✅ **주요 지표**: 금액, 변화율 등 핵심 정보 추출

이제 전체 플로우가 완성되었습니다!

