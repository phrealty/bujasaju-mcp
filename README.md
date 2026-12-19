# BujaSaju MCP Server — B2Agent Personality Analysis MCP (5 languages, true solar time, free taste 7 days · 35 calls · 5/day · 2 AI analyses/day · 5 total)

**Tell your agent what a customer is like — with numbers, not adjectives.**

An MCP server for the [BujaSaju B2Agent Personality Analysis API](https://bujasaju.net/en/api-personality.html).
Give it a birth date (optionally a time of birth and city) and it returns a temperament
profile as JSON: five-element ratios, yin/yang tendency, day master, twelve-animal group,
plus an analysis written for the exact question you asked — and the deterministic
**four-pillars chart** and **new-year forecast** computed from the same engine that runs
the Korean site (true solar time, solar terms, 5 languages: ko/en/ja/zh/es).

Use it when an agent or a CRM has to know "what kind of person is this?" and a prompt
answer keeps drifting between calls.

[![bujasaju-mcp MCP server](https://glama.ai/mcp/servers/phrealty/bujasaju-mcp/badges/score.svg)](https://glama.ai/mcp/servers/phrealty/bujasaju-mcp)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/phrealty/bujasaju-mcp)
[![M8ven Score](https://m8ven.ai/badge/mcp/phrealty-bujasaju-mcp-eqadqn?v=9e6b154e7fc70ede7600f9b91f323f9b)](https://m8ven.ai/mcp/phrealty-bujasaju-mcp-eqadqn?s=readme)
[![AllMCPs](https://allmcps.com/api/badge/bujasaju-mcp)](https://allmcps.com/mcp/bujasaju-mcp?verify=4c65e158-1115-48f6-9884-5df147d8dfec)

**Launch write-up:** [BujaSaju MCP v0.1.0 — Korean Saju personality data for AI agents](https://dev.to/bujasaju/bujasaju-mcp-v010-korean-saju-personality-data-for-ai-agents-and-which-fields-are-actually-5c19)
on DEV Community (also on [Hashnode](https://bujasaju.hashnode.dev/bujasaju-mcp-v0-1-0-korean-saju-personality-data-for-ai-agents-and-which-fields-are-actually-deterministic)).

- **Try it before installing:** the [Glama listing](https://glama.ai/mcp/servers/phrealty/bujasaju-mcp)
  and the [mcpservers.org directory entry](https://mcpservers.org/servers/phrealty/bujasaju-mcp)
  show the tool schemas, the graded quality checks and an online
  [MCP Inspector](https://glama.ai/mcp/inspector) session — no clone, no key.
- **Free taste — no card: 7 days, 35 calls in total, 5/day** (`chart` · `newyear` and
  `analyze_personality` all count) **· AI analyses 2/day and 5 in total**
  (`analyze_personality`) — real calculations for any birth date. **One free key per IP
  and email (no re-issue after expiry)**; a key is issued in about 5 seconds with just
  an email: <https://bujasaju.net/en/api-personality.html#sandbox>
- **Paid:** **$19 / 30 days** — commercial use, persistent key, bulk AI analysis with no
  daily cap: 100 calls (Starter) or 300 calls (Founder, first 50 seats).
  Pay with **PayPal** (international) or KakaoPay (Korea). Prepaid, no auto-renewal,
  unused calls carry over when you buy again.

---

## What is deterministic, and what is not

This matters more than any feature list.

| Returned field | Same birth data → | How it is produced |
|---|---|---|
| `saju_basics.ohang` (five elements) | **same values** | computed |
| `saju_basics.umyang` | **same value** | computed |
| `saju_basics.ilgan` (day master) | **same value** | computed |
| `saju_basics.twelve_animal` | **same value** | computed |
| `chart` — pillars, sipsin, unseong, daeun, seun | **same values** | computed (no LLM) |
| `newyear` — summary, 12 months, caution month | **same values** | rule engine (no LLM) |
| `saju_basics.summary` | wording may vary | LLM-written |
| `analysis.*` | wording may vary | LLM-written, keyed to your `requirements` |
| `recommendations`, `cautions` | wording may vary | LLM-written |

So: build segments, sorting, filters and stored CRM fields on the computed fields.
Use the sentences for display, drafts and talking points. The API does not sell an
accuracy score, and neither does this server.
True-solar-time correction uses the birth city's longitude and the equation of time
(the same Korean solar-term engine as the site).

Results are for reference. Do not use them as the sole basis for hiring, credit,
insurance, medical or other high-stakes decisions.

---

## Quick start

1. Get a free taste key (7 days · 35 calls total · 5/day · AI analyses 2/day and 5 total · one key per IP and email, no card):
   <https://bujasaju.net/en/api-personality.html#sandbox>

2. Install and run:

```bash
git clone https://github.com/phrealty/bujasaju-mcp.git
cd bujasaju-mcp
pip install -e .
export BUJASAJU_API_KEY="bsaju_..."   # or a free sbx_... key
python server.py          # speaks MCP over stdio
```

Or without cloning, straight from the repo:

```bash
uvx --from git+https://github.com/phrealty/bujasaju-mcp bujasaju-mcp
```

### Claude Desktop / Cursor

`claude_desktop_config.json` (macOS: `~/Library/Application Support/Claude/`,
Windows: `%APPDATA%\Claude\`):

```json
{
  "mcpServers": {
    "bujasaju": {
      "command": "python3",
      "args": ["/absolute/path/to/bujasaju-mcp/server.py"],
      "env": { "BUJASAJU_API_KEY": "bsaju_your_key_here" }
    }
  }
}
```

Restart the app, then ask: *"Use bujasaju to profile a customer born 1990-03-15 at 14:30
in Seoul, male — I need spending habits and price sensitivity for a CRM segment."*
Or: *"Use bujasaju chart for a birth on 1992-07-08 at 06:40 in Busan, female"* — the
four-pillars chart comes back without any LLM call.

### Other clients

| Client | How |
|---|---|
| MCP Inspector | `npx -y @modelcontextprotocol/inspector python server.py` |
| Any stdio host (Docker, CI, a homemade client) | run `python server.py` with `BUJASAJU_API_KEY` in the environment |
| Directories | [`glama.json`](https://glama.ai/mcp/servers/phrealty/bujasaju-mcp) and `smithery.yaml` are included so Glama and similar registries can index the repo and verify ownership |

### Templates in this repo

| Path | What |
|---|---|
| `templates/n8n-crm-personality-workflow.json` | n8n workflow: webhook → profile → segment branch → JSON (14 nodes) |
| `templates/langchain_b2agent_tool.py` | LangChain / LangGraph `StructuredTool`, errors as readable text |
| `templates/README.md` | import steps, Header Auth credential, request/response examples |

---

## Tools

- **`analyze_personality`** — Analyse one person from birth data (date, optional birth time and city) and return a JSON temperament profile: five-element ratios, yin/yang, day master, twelve-animal group, plus an `analysis` written for the `requirements` you pass. Costs 1 call (500 credits + 100 per 100 characters of `requirements`). Free taste: AI analyses 2/day and 5 in total over 7 days; paid plans have no daily cap.
- **`chart`** — Four pillars (saju chart) as JSON: year/month/day/hour pillars with stems, branches, elements, yin/yang, ten gods (sipsin), twelve stages (unseong), hidden stems (jijanggan), relations, strength, yongsin, major-luck cycles (daeun, when `gender` is given) and the annual pillar (seun) for `target_year`. Pure calculation, no LLM. Paid keys: 100 credits (0.2 call); free taste: 1 of the 5 daily free calls (35 in total over 7 days).
- **`newyear`** — New-year forecast for `target_year` (default 2027) from the deterministic rule engine (same engine as the site's /2027): headline and year score, highlights, best/weakest months, the month to watch, 12 lunar months of flow, recommended actions, lucky items and samjae. No LLM. Paid keys: 500 credits (1 call); free taste: 1 of the 5 daily free calls (35 in total over 7 days).
- **`get_api_usage`** — Read the calls and credits left, the plan id and the period end for the configured API key. Free, no credits. Takes no arguments.
- **`list_api_plans`** — List the public price list (incl. the free taste tier) and the remaining Founder seats. Free and needs no API key. Takes no arguments.

### Tool annotations

All five tools declare the four MCP behaviour hints in `tools/list`, so a host can
plan without guessing:

| Tool | `readOnlyHint` | `destructiveHint` | `idempotentHint` | `openWorldHint` |
|---|---|---|---|---|
| `analyze_personality` | `true` | `false` | `true` | `true` |
| `chart` | `true` | `false` | `true` | `true` |
| `newyear` | `true` | `false` | `true` | `true` |
| `get_api_usage` | `true` | `false` | `true` | `true` |
| `list_api_plans` | `true` | `false` | `true` | `true` |

Read `readOnlyHint: true` as "this tool changes nothing on the server": the only thing a
call spends is BujaSaju quota, and the descriptions say so.
`openWorldHint: true` means every call leaves the sandbox for `bujasaju.net` over HTTPS.

### `analyze_personality`

| Argument | Required | Notes |
|---|---|---|
| `name` | yes | Name or label of the person |
| `birth_date` | yes | `YYYY-MM-DD` (also accepts `1990/3/15`) |
| `gender` | yes | `male` / `female` (남/여 accepted) |
| `requirements` | yes | What to analyse, in the response language. Be specific. |
| `birth_time` | no | `HH:MM` 24h. `오시`-style two-hour labels are read as the middle of the block. Omit if unknown. |
| `birth_city` | no | `Seoul`, `Busan`, `Tokyo`, … Used for the true-solar-time correction. Defaults to Seoul. |
| `calendar` | no | `solar` (default), `lunar`, `lunar_leap` |
| `lang` | no | `ko`, `en`, `ja`, `zh`, `es` (default `en`) |

The API key is **not** a tool argument. It comes from `BUJASAJU_API_KEY`, so it never
lands in a transcript, a tool-call log or a model prompt.

### `chart`

| Argument | Required | Notes |
|---|---|---|
| `birth_date` | yes | `YYYY-MM-DD` |
| `birth_time` | no | `HH:MM` 24h; omitted → hour pillar is left out |
| `gender` | no | `male` / `female`; given → daeun (major luck) is calculated |
| `birth_city` | no | Used for true-solar-time correction. Defaults to Seoul. |
| `calendar` | no | `solar` (default), `lunar`, `lunar_leap` |
| `target_year` | no | Year for the annual pillar (seun), 1900–2100 (default 2027) |
| `lang` | no | Glossary language: `ko`, `en`, `ja`, `zh`, `es` (default `en`) |
| `use_eot` | no | Equation-of-time correction; omit for the server default (on) |

### `newyear`

Same arguments as `chart` (the equation of time applies here too). Returns
`data.summary` (year_score, headline), highlights, best_months, weakest_months,
`caution_month`, the 12 lunar months, recommended_actions, lucky and samjae.

### `get_api_usage`

No arguments. Returns the API's own usage JSON: the plan, the calls left (and for the
free taste the calls left in total and today, the AI analyses left today and in total —
`analyze_daily_limit` / `analyze_daily_remaining` / `analyze_total_limit` /
`analyze_total_remaining` — and the daily limit), and the end of the current period.
Use it before a batch run to check that the key still has calls. It costs no quota.

### `list_api_plans`

No arguments, no key. Returns the public price list: the free taste (7 days · 35 calls
in total · 5/day · AI analyses 2/day and 5 total · one key per IP and email, no card),
Starter (100 calls / 30 days) and Founder (300 calls / 30 days, first 50 seats), both $19
and both commercial use · persistent key · bulk AI analysis (no daily cap), with the
Founder seats left, plus the endpoint list.

### Example response (abridged)

```json
{
  "status": "success",
  "data": {
    "subject": { "name": "Hong Gil-dong", "birth": "1990-03-15", "gender": "남" },
    "saju_basics": {
      "ohang": { "금": 2, "목": 1, "수": 1, "화": 3, "토": 1 },
      "umyang": "양",
      "ilgan": "壬 (임수 - 양수)",
      "twelve_animal": "말띠 (午)",
      "summary": "A dynamic temperament with inclusiveness and wisdom..."
    },
    "analysis": {
      "Overall Spending Tendencies": "Rationality and impulsiveness coexist...",
      "Luxury Brand Preference": "Interest in brands that reflect social status..."
    },
    "recommendations": ["Develop a budget plan", "Apply the 24-hour rule"],
    "cautions": ["Be wary of conspicuous consumption"]
  },
  "credits_used": 500,
  "calls_remaining": 99,
  "plan_id": "api_starter29",
  "period_end": "2027-01-06 12:00:00",
  "quota_remaining": 49500
}
```

`analysis` keys are generated from your `requirements`, so the same endpoint returns
spending habits for e-commerce, risk tolerance for fintech, or job fit for HR.

Free-taste responses also carry `free_tier: true`, `calls_limit` (35), `daily_limit`
(5), `daily_remaining`, `analyze_daily_limit` (2), `analyze_daily_remaining`,
`analyze_total_limit` (5), `analyze_total_remaining` and `days` (7), and the HTTP
headers `X-Free-Tier: true`, `X-Daily-Limit: 5`, `X-Daily-Remaining`,
`X-Analyze-Daily-Limit: 2`, `X-Analyze-Daily-Remaining`, `X-Analyze-Total-Limit: 5`,
`X-Analyze-Total-Remaining`, `X-Quota-Limit: 35`, `X-Quota-Remaining`.

---

## Notes and limits

- **City level, not coordinates.** There is no latitude/longitude parameter; the birth
  city name is used for the true-solar-time correction. Do not claim minute-level
  longitude precision.
- **Korean four-pillars rules.** The calculation follows Korean saju conventions
  (solar terms, midnight/late-*ja* handling, historical Korean time zones). It is not
  Western astrology.
- **`analysis` values are strings.** If you need scores or sortable numbers, derive them
  yourself from `ohang` / `umyang` — or use `chart`, which returns numeric counts and scores.
- **No retries by default.** A timed-out POST may already be billed, so the client does
  not retry. Check `get_api_usage` first.
- **Personal data.** The call sends a name, birth date, gender (and optionally time and
  city). Decide about consent, processor/transfer notices and retention before sending
  real customer data.
- **Free taste limits.** No card required — a taste only:
  - **7 days · 35 calls in total · 5 calls per day.** Every free call counts —
    `chart`, `newyear` and `analyze_personality` alike.
  - AI personality analysis (`analyze_personality`) is further limited to **2 calls per
    day and 5 calls in total** over the 7 days. Past that the API answers
    `429 sandbox_analyze_daily_limit` or `429 sandbox_analyze_total_limit` with the
    upgrade link <https://bujasaju.net/api-personality.html> — paid plans are commercial
    use, persistent key, bulk AI analysis with no daily cap.
  - **One free key per IP and email for life — no re-issue after expiry.** A duplicate
    request answers `409 already_issued` (email) or `429 sandbox_ip_already_issued`
    (IP), each with the upgrade link.
  - Per-IP safety cap: 15 free calls per day. Over the daily limit the API answers
    `429 sandbox_daily_limit`; over the period limit `429 sandbox_exhausted`; after
    7 days `402 sandbox_expired`.

Error codes you can branch on: `missing_api_key`, `invalid_api_key_format`,
`invalid_api_key` (401), `no_active_plan`, `sandbox_expired` (402), `already_issued`
(409), `sandbox_daily_limit`, `sandbox_analyze_daily_limit`,
`sandbox_analyze_total_limit`, `sandbox_ip_daily_limit`, `sandbox_ip_already_issued`,
`sandbox_exhausted`, `plan_limit_reached` (429).

---

## Development

```bash
pip install -e ".[dev]"
pytest
```

The suite runs entirely against `httpx.MockTransport` — no key, no network, no credits.
It covers input normalisation, the request the server actually sends, error mapping,
the MCP tool schemas, the registry manifests, and a scan that fails the build if an API
key ever gets committed.

```
bujasaju_mcp/
  client.py   HTTP client, normalisation, error mapping (no MCP dependency)
  server.py   FastMCP tools and instructions
server.py     entry point (`python server.py`)
templates/    n8n workflow, LangChain tool and their README
tests/        pytest suite
```

`mcp` is pinned to `<2` because FastMCP was renamed to `MCPServer` in SDK v2.

## License

MIT — see [LICENSE](LICENSE). The API itself is a paid service with its own terms;
the license covers this code only.

---

## 국문 요약

- **무엇:** 부자사주닷넷 B2Agent 성향분석 API를 MCP 서버로 감싼 것입니다. Claude Desktop,
  Cursor 같은 MCP 클라이언트에 붙이면 에이전트가 고객 성향을 **JSON 값**으로 받아 씁니다.
  도구 5개: `analyze_personality`(성향분석) · `chart`(만세력 원국) · `newyear`(신년운세) ·
  `get_api_usage` · `list_api_plans`.
- **무료 맛보기 키:** 이메일만으로 약 5초 만에 무료 키(`sbx_`) 발급, 카드 없음,
  **무료 맛보기: 7일 유효 · 총 35회 · 하루 5회(계산 `chart`·`newyear` 포함 전체 무료 호출) ·
  AI 해석(`analyze_personality`) 하루 2회·총 5회 · IP·이메일당 1회 발급(만료 후 재발급 불가) /
  유료: 상업용 · 지속 키 · AI 해석 대량 호출(하루 제한 없음)**, 임의 생년월일 실제 계산
  → <https://bujasaju.net/en/api-personality.html#sandbox>
- **유료:** **$19 / 30일** — 상업용 · 지속 키 · AI 해석 대량 호출(하루 제한 없음) ·
  100회(스타터) 또는 300회(파운더, 선착순 50명). 해외는 **PayPal**, 국내는 카카오페이.
  30일 선불, 자동결제 없음, 재결제 시 남은 횟수 이월.
- **고정값과 생성 문장의 구분(중요):** 오행 비율·음양·일간·십이지, `chart`의 원국·십신·운성·대운·세운,
  `newyear`의 12달 운세는 **계산 필드로, 같은 생년월일이면 항상 같은 값**입니다. `analyze_personality`의
  `summary`·`analysis`·`recommendations`·`cautions`만 LLM이 요청 관점에 맞춰 쓰는 **문장**이라
  표현이 달라질 수 있습니다. 세그먼트·정렬·필터는 계산 필드에만 거세요.
- **키는 도구 인자로 받지 않습니다.** `BUJASAJU_API_KEY` 환경변수에서만 읽으므로 대화록·로그에
  키가 남지 않습니다.
- **한계:** 출생지는 도시명 단위(좌표 파라미터 없음), 한국 사주 규칙 기준, 결과는 참고용이며
  채용·신용·의료 같은 고위험 판단의 단독 근거로 쓰지 않습니다.
