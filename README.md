# BujaSaju MCP Server

**Tell your agent what a customer is like — with numbers, not adjectives.**

An MCP server for the [BujaSaju personality API](https://bujasaju.net/en/api-personality.html).
Give it a birth date (optionally a time of birth and city) and it returns a temperament
profile as JSON: five-element ratios, yin/yang tendency, day master, twelve-animal group,
plus an analysis written for the exact question you asked.

Use it when an agent or a CRM has to know "what kind of person is this?" and a prompt
answer keeps drifting between calls.

[![bujasaju-mcp MCP server](https://glama.ai/mcp/servers/phrealty/bujasaju-mcp/badges/score.svg)](https://glama.ai/mcp/servers/phrealty/bujasaju-mcp)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/phrealty/bujasaju-mcp)
[![M8ven Score](https://m8ven.ai/badge/mcp/phrealty-bujasaju-mcp-eqadqn?v=9e6b154e7fc70ede7600f9b91f323f9b)](https://m8ven.ai/mcp/phrealty-bujasaju-mcp-eqadqn?s=readme)
[![AllMCPs](https://allmcps.com/api/badge/bujasaju-mcp?style=standard)](https://allmcps.com/mcp/bujasaju-mcp?verify=4c65e158-1115-48f6-9884-5df147d8dfec)

**Launch write-up:** [BujaSaju MCP v0.1.0 — Korean Saju personality data for AI agents](https://dev.to/bujasaju/bujasaju-mcp-v010-korean-saju-personality-data-for-ai-agents-and-which-fields-are-actually-5c19)
on DEV Community (also on [Hashnode](https://bujasaju.hashnode.dev/bujasaju-mcp-v0-1-0-korean-saju-personality-data-for-ai-agents-and-which-fields-are-actually-deterministic)).

- **Try it before installing:** the [Glama listing](https://glama.ai/mcp/servers/phrealty/bujasaju-mcp)
  and the [mcpservers.org directory entry](https://mcpservers.org/servers/phrealty/bujasaju-mcp)
  show the tool schemas, the graded quality checks and an online
  [MCP Inspector](https://glama.ai/mcp/inspector) session — no clone, no key.
- **Free key in ~5 seconds** — email only, no card, 20 calls over 7 days:
  <https://bujasaju.net/en/api-personality.html#sandbox>
- **Paid:** **$19 / 30 days** — 100 calls (Starter) or 300 calls (Founder, first 50 seats).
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
| `saju_basics.summary` | wording may vary | LLM-written |
| `analysis.*` | wording may vary | LLM-written, keyed to your `requirements` |
| `recommendations`, `cautions` | wording may vary | LLM-written |

So: build segments, sorting, filters and stored CRM fields on the computed fields.
Use the sentences for display, drafts and talking points. The API does not sell an
accuracy score, and neither does this server.

Results are for reference. Do not use them as the sole basis for hiring, credit,
insurance, medical or other high-stakes decisions.

---

## Quick start

1. Get a free key (20 calls, 7 days, no card):
   <https://bujasaju.net/en/api-personality.html#sandbox>

2. Install and run:

```bash
git clone https://github.com/phrealty/bujasaju-mcp.git
cd bujasaju-mcp
pip install -e .
export BUJASAJU_API_KEY="bsaju_..."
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

- **`analyze_personality`** — Analyse one person from birth data (date, optional birth time and city) and return a JSON temperament profile: five-element ratios, yin/yang, day master, twelve-animal group, plus an `analysis` written for the `requirements` you pass. Costs 1 call (500 credits + 100 per 100 characters of `requirements`).
- **`get_api_usage`** — Read the calls and credits left, the plan id and the period end for the configured API key. Free, no credits. Takes no arguments.
- **`list_api_plans`** — List the public price list and the remaining Founder seats. Free and needs no API key. Takes no arguments.

### Tool annotations

All three tools declare the four MCP behaviour hints in `tools/list`, so a host can
plan without guessing:

| Tool | `readOnlyHint` | `destructiveHint` | `idempotentHint` | `openWorldHint` |
|---|---|---|---|---|
| `analyze_personality` | `true` | `false` | `true` | `true` |
| `get_api_usage` | `true` | `false` | `true` | `true` |
| `list_api_plans` | `true` | `false` | `true` | `true` |

Read `readOnlyHint: true` as "this tool changes nothing on the server": the only thing a
call spends is BujaSaju credits, and `analyze_personality` says so in its description.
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

### `get_api_usage`

No arguments. Returns the API's own usage JSON for the key in `BUJASAJU_API_KEY` — the
plan, the calls left and the end of the current period, the same fields `analyze_personality`
reports back after each call. Use it before a batch run to check that the key still has
calls. It costs no credits.

### `list_api_plans`

No arguments, no key. Returns the public price list: Starter (100 calls / 30 days) and
Founder (300 calls / 30 days, first 50 seats), both $19, with the Founder seats left.
Useful when an agent has to tell a user what a key costs before they buy one.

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

---

## Notes and limits

- **City level, not coordinates.** There is no latitude/longitude parameter; the birth
  city name is used for the true-solar-time correction. Do not claim minute-level
  longitude precision.
- **Korean four-pillars rules.** The calculation follows Korean saju conventions
  (solar terms, midnight/late-*ja* handling, historical Korean time zones). It is not
  Western astrology.
- **`analysis` values are strings.** If you need scores or sortable numbers, derive them
  yourself from `ohang` / `umyang`.
- **No retries by default.** A timed-out POST may already be billed, so the client does
  not retry. Check `get_api_usage` first.
- **Personal data.** The call sends a name, birth date, gender (and optionally time and
  city). Decide about consent, processor/transfer notices and retention before sending
  real customer data.
- **Trial limits.** 20 calls, 7 days, 5 calls per day, one key per person. When the trial
  is used up the API answers `429 sandbox_exhausted`; the hint points at pricing.

Error codes you can branch on: `missing_api_key`, `invalid_api_key_format`,
`invalid_api_key` (401), `no_active_plan`, `sandbox_expired` (402),
`sandbox_daily_limit`, `sandbox_exhausted`, `plan_limit_reached` (429).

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

- **무엇:** 부자사주닷넷 성향분석 API를 MCP 서버로 감싼 것입니다. Claude Desktop,
  Cursor 같은 MCP 클라이언트에 붙이면 에이전트가 고객 성향을 **JSON 값**으로 받아 씁니다.
- **무료 키:** 이메일만으로 약 5초 만에 20회 체험 키(`sbx_`) 발급, 카드 없음, 7일·하루 5회
  → <https://bujasaju.net/en/api-personality.html#sandbox>
- **유료:** **$19 / 30일** — 100회(스타터) 또는 300회(파운더, 선착순 50명). 해외는
  **PayPal**, 국내는 카카오페이. 30일 선불, 자동결제 없음, 재결제 시 남은 횟수 이월.
- **고정값과 생성 문장의 구분(중요):** 오행 비율·음양·일간·십이지 같은 **계산 필드는 같은
  생년월일이면 항상 같은 값**입니다. `summary`·`analysis`·`recommendations`·`cautions`는
  LLM이 요청 관점에 맞춰 쓰는 **문장**이라 표현이 달라질 수 있습니다. 세그먼트·정렬·필터는
  계산 필드에만 거세요.
- **키는 도구 인자로 받지 않습니다.** `BUJASAJU_API_KEY` 환경변수에서만 읽으므로 대화록·로그에
  키가 남지 않습니다.
- **한계:** 출생지는 도시명 단위(좌표 파라미터 없음), 한국 사주 규칙 기준, 결과는 참고용이며
  채용·신용·의료 같은 고위험 판단의 단독 근거로 쓰지 않습니다.
