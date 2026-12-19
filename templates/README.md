# n8n · LangChain 템플릿 (부자사주닷넷 성향분석 API)

CRM·에이전트에 성향 프로파일을 붙이는 **복붙용 템플릿** 두 개입니다.
공통 전제는 하나입니다. **호출 1회 = 1건 과금(500크레딧)**, `requirements` 100자마다 100크레딧 추가.
그래서 두 템플릿 모두 **고객 1명당 1회 호출 → 필드 저장 → 이후에는 저장된 필드로만 사용**하는 구조입니다.

| 파일 | 무엇 |
|---|---|
| `n8n-crm-personality-workflow.json` | n8n에 그대로 import 하는 워크플로 (Webhook → 성향분석 → 세그먼트 분기 → JSON 응답) |
| `langchain_b2agent_tool.py` | LangChain / LangGraph 에이전트에 붙이는 `StructuredTool` 2종 |
| `tests/test_langchain_b2agent_tool.py` | 키·네트워크 없이 도는 스텁 테스트 (pytest) |
| `build_n8n_workflow.py` | 위 n8n JSON을 생성하는 스크립트 (수정 후 재생성용) |

무료 맛보기 키(이메일만, 카드 없음, 약 5초, 7일 · 총 35회 · 하루 5회 · AI 해석 하루 2회·총 5회 · IP·이메일당 1회 발급(재발급 불가) · 임의 생년월일 실제 계산): <https://bujasaju.net/en/api-personality.html#sandbox>

---

## 1. n8n 워크플로

### 가져오기

1. n8n 좌측 **Workflows → Import from File**(또는 JSON 복사 후 **Import from Clipboard**)로
   `n8n-crm-personality-workflow.json` 을 엽니다.
2. **Credentials → Create New → Header Auth** 로 자격증명을 하나 만듭니다.
   - Name: `BujaSaju API key` (아무 이름이나 가능)
   - Header Name: `Authorization`
   - Header Value: `Bearer bsaju_...` (무료 `sbx_...` 키도 동일)
3. `Analyze Personality` (HTTP Request) 노드에서 만든 자격증명을 선택합니다.
4. **Active** 로 켜면 웹훅이 열립니다: `POST https://<your-n8n-host>/webhook/bujasaju-crm`

> 환경변수로 쓰고 싶다면 3번 대신 HTTP Request 노드의 Authentication을 `None`으로 두고
> 헤더에 `Authorization` = `=Bearer {{ $env.BUJASAJU_API_KEY }}` 를 추가해도 됩니다.
> 다만 키가 n8n 환경변수에 남으므로, 팀 운영에서는 Header Auth 자격증명 쪽이 안전합니다.

### 흐름 (14개 노드)

```
CRM Webhook ─ Normalize Input ─ Input Valid? ─┬─ true ─ Analyze Personality ─ Build Segment ─ API OK? ─┬─ true ─ Route Element ─┬ Set Segment · 목 ─┐
                                             │                                                        │                        ├ Set Segment · 화 ─┤
                                             └─ false ─ Respond Error ◀────────────────────────────────┴─ false ────────────────┤ ...               │
                                                                                                                                          Respond ◀──┘
```

- **Normalize Input** (Code): `name`·`birth_date`·`gender`·`requirements` 검증.
  `male/female`↔`남/여`, `1990/3/5`→`1990-03-05`, `1430`·`오시(11~13시)`→`12:00`,
  `solar/lunar`→`양력/음력`, `lang` 정규화.
- **Analyze Personality** (HTTP Request): `POST https://bujasaju.net/api/personality/analyze`,
  `Bearer` 헤더, 60초 타임아웃, `neverError + fullResponse` 라서 4xx/5xx도 다음 노드로 넘겨 본문을 읽습니다.
- **Build Segment** (Code): `saju_basics.ohang` 의 최댓값으로 오행 세그먼트(목·화·토·금·수)를 정하고
  (`$json.segment_element`), API 오류면 `ok:false` 로 돌립니다. **문장 필드가 아니라 계산 필드만** 씁니다.
- **Route Element** (Switch): 5개 오행 중 하나로 분기. 각 `Set Segment · X` 노드가
  `segment_tag`(예: `precise-value`)와 `segment_action`(한 줄 플레이북)을 붙입니다.
- **Respond**: `ok`, `segment`, `subject`, `saju_basics`, `analysis`, `recommendations`,
  `cautions`, `usage` 를 JSON으로 반환.
- **Respond Error**: 입력이 잘못되었거나 API가 실패하면 **HTTP 400** 과 함께
  `{ok:false, error, message, upstream_status}` 를 반환합니다. API가 429(일일 한도)로 막았는지
  401(키 문제)인지는 본문의 `upstream_status` 로 구분합니다 — 호출하는 쪽이 재시도 여부를 판단하기 쉽게 하려는 선택입니다.
  상태코드를 그대로 넘기고 싶다면 이 노드의 Options → Response Code 를 `{{ $json.upstream_status }}` 같은 표현식으로 바꾸면 됩니다.

### 요청 예시

```bash
curl -s -X POST "https://<your-n8n-host>/webhook/bujasaju-crm" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Hong Gil-dong",
    "birth_date": "1990-03-15",
    "gender": "male",
    "birth_time": "14:30",
    "birth_city": "Seoul",
    "requirements": "spending habits, price sensitivity and impulse buying",
    "lang": "en"
  }'
```

### 응답 예시 (축약)

```json
{
  "ok": true,
  "segment": {
    "element": "화",
    "umyang": "양",
    "tag": "expressive-social",
    "action": "Lead with social proof, visible status and limited drops; keep the offer vivid and immediate."
  },
  "saju_basics": {
    "ohang": { "금": 2, "목": 1, "수": 1, "화": 3, "토": 1 },
    "umyang": "양",
    "ilgan": "壬 (임수 - 양수)",
    "twelve_animal": "말띠 (午)",
    "summary": "..."
  },
  "analysis": { "Overall Spending Tendencies": "..." },
  "recommendations": ["..."],
  "cautions": ["..."],
  "usage": { "credits_used": 500, "calls_remaining": 99, "plan_id": "api_starter29", "period_end": "..." }
}
```

### 운영 팁

- **고객 1명당 한 번만 호출**하세요. 결과의 `saju_basics` 3개 필드(오행 분포·음양·일간)를
  CRM 커스텀 필드에 저장하면, 이후 세그먼트·문안 선택은 API 호출 없이 필드만으로 됩니다.
- 웹훅은 인증이 없습니다. 공개 URL에 그대로 두지 말고, n8n 앞단(리버스 프록시·Basic Auth)이나
  웹훅 노드의 **Authentication** 옵션으로 보호하세요.
- `Set Segment` 의 `segment_action` 문구는 **출발점**입니다. 우리 데이터로 A/B 테스트해서 바꾸세요.
- 재시도는 기본으로 넣지 않았습니다. 타임아웃 후 재시도는 **이중 과금**이 될 수 있으니,
  `GET /api/personality/usage` 로 남은 횟수를 먼저 확인하세요.

---

## 2. LangChain / LangGraph

```bash
pip install langchain-core httpx
export BUJASAJU_API_KEY="bsaju_..."
python langchain_b2agent_tool.py      # 에이전트가 보는 도구 스키마 출력 (호출·과금 없음)
```

```python
from langchain_b2agent_tool import TOOLS

profile = TOOLS[0].invoke({
    "name": "Hong Gil-dong",
    "birth_date": "1990-03-15",
    "gender": "male",
    "birth_time": "14:30",
    "birth_city": "Seoul",
    "requirements": "spending habits and price sensitivity",
})
```

LangGraph:

```python
from langgraph.prebuilt import create_react_agent
from langchain_b2agent_tool import TOOLS

agent = create_react_agent("anthropic:claude-sonnet-4-5", TOOLS)
agent.invoke({"messages": [("user",
    "Profile a customer born 1990-03-15 at 14:30 in Seoul, male, for spending habits, "
    "then write the first line of a re-engagement email.")]})
```

- 도구는 **문자열(JSON)** 을 돌려줍니다. 오류는 예외 대신 `ERROR: ...` 로 시작하는 문장이라
  에이전트가 이유(401/429/날짜 형식)를 읽고 스스로 고칠 수 있습니다.
- 키는 도구 인자가 아니라 `BUJASAJU_API_KEY` 환경변수에서만 읽습니다. 프롬프트·트레이스에 키가 남지 않습니다.
- `bujasaju_usage` 는 과금 없는 사용량 조회입니다.

### 테스트

```bash
pip install pytest
python -m pytest tests -q       # 8 passed — 키·네트워크 없이 httpx.MockTransport 로만 검증
```

---

## 3. 문구에 쓸 때 지킬 선

- 오행 분포·음양·일간·십이지 같은 **계산 필드는 같은 생년월일이면 같은 값**입니다.
  `summary`·`analysis`·`recommendations`·`cautions` 는 **LLM이 쓰는 문장**이라 호출마다 표현이 달라집니다.
- "정확도 ○%", "예측 적중률", "무제한", "공식 MCP" 같은 표현은 쓰지 않습니다.
- 결과는 참고용입니다. 채용·신용·의료 같은 고위험 판단의 단독 근거로 쓰지 않습니다.
- 가격은 **$19 / 30일**(스타터 100회, 파운더 300회·선착순 50명), 30일 선불·자동결제 없음입니다.
