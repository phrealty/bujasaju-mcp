#!/usr/bin/env python3
"""Builds templates/n8n-crm-personality-workflow.json (run once, keeps the JSON exact)."""

import json
import uuid
from pathlib import Path

NS = uuid.UUID("8f0b1c2d-3e4f-4a5b-9c6d-7e8f9a0b1c2d")
ROOT = Path(__file__).resolve().parent
WEBHOOK_ID = str(uuid.uuid5(NS, "webhook"))


def nid(name: str) -> str:
    return str(uuid.uuid5(NS, name))


NORMALIZE_JS = r"""// Validate and normalise the incoming JSON.
// Accepts male/female or 남/여, HH:MM, "1430" or 오시(11~13시), and solar/lunar.
const raw = $input.first().json;
const src = raw.body && typeof raw.body === 'object' ? raw.body : raw;

const fail = (message) => [{ json: { ok: false, status: 400, error: 'invalid_input', message } }];

const name = String(src.name ?? '').trim();
const birthRaw = String(src.birth_date ?? src.birth ?? '').trim();
const genderRaw = String(src.gender ?? '').trim().toLowerCase();
const requirements = String(src.requirements ?? '').trim();

if (!name) return fail('name is required');
if (!birthRaw) return fail('birth_date is required (YYYY-MM-DD)');
if (!requirements) return fail('requirements is required — say what to analyse');
if (requirements.length > 2000) return fail('requirements must be 2000 characters or fewer');

const m = birthRaw.match(/^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$/);
if (!m) return fail('birth_date must be YYYY-MM-DD');
const birth = `${m[1]}-${String(m[2]).padStart(2, '0')}-${String(m[3]).padStart(2, '0')}`;
const parsed = new Date(`${m[1]}-${m[2]}-${m[3]}T00:00:00Z`);
if (Number.isNaN(parsed.getTime()) || parsed.getUTCFullYear() !== Number(m[1])
    || parsed.getUTCMonth() + 1 !== Number(m[2]) || parsed.getUTCDate() !== Number(m[3])) {
  return fail('birth_date is not a real date');
}

const genders = { male: '남', m: '남', man: '남', 남: '남', 남성: '남',
                  female: '여', f: '여', woman: '여', 여: '여', 여성: '여' };
const gender = genders[genderRaw];
if (!gender) return fail("gender must be 'male' or 'female'");

let birth_hour;
const timeRaw = String(src.birth_time ?? src.birth_hour ?? '').trim();
if (timeRaw && !/^(unknown|none|모름|미상)$/i.test(timeRaw)) {
  let hhmm = timeRaw.match(/(\d{1,2})\s*:\s*(\d{2})/);
  if (hhmm) {
    birth_hour = `${String(hhmm[1]).padStart(2, '0')}:${hhmm[2]}`;
  } else if (/^\d{4}$/.test(timeRaw)) {
    birth_hour = `${timeRaw.slice(0, 2)}:${timeRaw.slice(2)}`;
  } else {
    const range = timeRaw.match(/(\d{1,2})\s*[-~–]\s*(\d{1,2})/);
    if (range) {
      const mins = (Number(range[1]) * 60 + ((Number(range[2]) - Number(range[1]) + 24) % 24) * 30) % 1440;
      birth_hour = `${String(Math.floor(mins / 60)).padStart(2, '0')}:${String(mins % 60).padStart(2, '0')}`;
    }
  }
  if (birth_hour && !/^([01]\d|2[0-3]):[0-5]\d$/.test(birth_hour)) {
    return fail('birth_time must be HH:MM');
  }
}

const calRaw = String(src.cal_type ?? src.calendar ?? 'solar').trim().toLowerCase();
const calendars = { solar: '양력', 양력: '양력', lunar: '음력', 음력: '음력',
                    lunar_leap: '음력윤달', leap: '음력윤달', 윤달: '음력윤달', 음력윤달: '음력윤달' };
const cal_type = calendars[calRaw];
if (!cal_type) return fail("cal_type must be 'solar', 'lunar' or 'lunar_leap'");

const langRaw = String(src.lang ?? 'en').trim().toLowerCase();
const langs = { ko: 'ko', kr: 'ko', en: 'en', ja: 'ja', jp: 'ja', zh: 'zh', cn: 'zh', es: 'es' };
const lang = langs[langRaw];
if (!lang) return fail('lang must be ko, en, ja, zh or es');

const birth_city = String(src.birth_city ?? '').trim();

return [{ json: {
  ok: true,
  name,
  birth,
  gender,
  requirements,
  cal_type,
  lang,
  ...(birth_hour ? { birth_hour } : {}),
  ...(birth_city ? { birth_city } : {}),
} }];
"""

SEGMENT_JS = r"""// Turn the API answer into a segment built only on computed fields.
// ohang / umyang / ilgan / twelve_animal are the same for the same birth data.
const item = $input.first().json;
const status = Number(item.statusCode ?? 200);
const body = (item.body && typeof item.body === 'object') ? item.body : item;

if (status >= 400 || body.status === 'error') {
  return [{ json: {
    ok: false,
    status: status >= 400 ? status : 502,
    error: body.code || 'api_error',
    message: body.message || 'The BujaSaju API returned an error',
  } }];
}

const data = body.data || {};
const basics = data.saju_basics || {};
const ohang = basics.ohang || {};

// Highest element wins; ties break in this order (목 → 화 → 토 → 금 → 수).
const order = ['목', '화', '토', '금', '수'];
let element = '토';
let best = -1;
for (const key of order) {
  const value = Number(ohang[key] ?? 0);
  if (value > best) { best = value; element = key; }
}

return [{ json: {
  ok: true,
  ...body,
  segment_element: element,
  segment_umyang: basics.umyang || '',
} }];
"""

RESPOND_SUCCESS = r"""={{ JSON.stringify({
  ok: true,
  segment: {
    element: $json.segment_element,
    umyang: $json.segment_umyang,
    tag: $json.segment_tag,
    action: $json.segment_action,
  },
  subject: $json.data && $json.data.subject,
  saju_basics: $json.data && $json.data.saju_basics,
  analysis: $json.data && $json.data.analysis,
  recommendations: $json.data && $json.data.recommendations,
  cautions: $json.data && $json.data.cautions,
  usage: {
    credits_used: $json.credits_used,
    calls_remaining: $json.calls_remaining,
    plan_id: $json.plan_id,
    period_end: $json.period_end,
  },
}) }}"""

RESPOND_ERROR = r"""={{ JSON.stringify({
  ok: false,
  error: $json.error,
  message: $json.message,
  upstream_status: $json.status,
  hint: 'Free taste key (email only, no card; 7 days, 35 calls total, 5/day, AI analyses 2/day and 5 total, one key per IP and email): https://bujasaju.net/en/api-personality.html#sandbox',
}) }}"""


def node(name, ntype, version, params, x, y, **extra):
    data = {
        "parameters": params,
        "id": nid(name),
        "name": name,
        "type": ntype,
        "typeVersion": version,
        "position": [x, y],
    }
    data.update(extra)
    return data


def if_node(name, left, operator, right, x, y, right_is_expression=False):
    return node(
        name,
        "n8n-nodes-base.if",
        2.2,
        {
            "conditions": {
                "options": {
                    "caseSensitive": True,
                    "leftValue": "",
                    "typeValidation": "loose",
                    "version": 2,
                },
                "conditions": [
                    {
                        "id": nid(name + "-cond"),
                        "leftValue": left,
                        "rightValue": right,
                        "operator": operator,
                    }
                ],
                "combinator": "and",
            },
            "options": {},
        },
        x,
        y,
    )


SEGMENTS = [
    ("목", "Wood", "growth-explorer",
     "Lead with new categories and what they can grow into; discovery framing beats discounts."),
    ("화", "Fire", "expressive-social",
     "Lead with social proof, visible status and limited drops; keep the offer vivid and immediate."),
    ("토", "Earth", "steady-loyal",
     "Lead with reliability, bundles and loyalty terms; long-term value over novelty."),
    ("금", "Metal", "precise-value",
     "Lead with specifications, comparisons and price-per-value; let the numbers do the selling."),
    ("수", "Water", "adaptive-researcher",
     "Lead with reviews and deep information, then step back; no-pressure follow-up converts."),
]

nodes = [
    node(
        "CRM Webhook",
        "n8n-nodes-base.webhook",
        2,
        {
            "httpMethod": "POST",
            "path": "bujasaju-crm",
            "responseMode": "responseNode",
            "options": {},
        },
        -320,
        0,
        webhookId=WEBHOOK_ID,
    ),
    node("Normalize Input", "n8n-nodes-base.code", 2, {"jsCode": NORMALIZE_JS}, -120, 0),
    if_node(
        "Input Valid?",
        "={{ $json.ok }}",
        {"type": "boolean", "operation": "true", "singleValue": True},
        True,
        80,
        0,
    ),
    node(
        "Analyze Personality",
        "n8n-nodes-base.httpRequest",
        4.2,
        {
            "method": "POST",
            "url": "https://bujasaju.net/api/personality/analyze",
            "authentication": "genericCredentialType",
            "genericAuthType": "httpHeaderAuth",
            "sendBody": True,
            "specifyBody": "json",
            "jsonBody": (
                "={{ JSON.stringify({ name: $json.name, birth: $json.birth,"
                " gender: $json.gender, requirements: $json.requirements,"
                " birth_hour: $json.birth_hour || undefined,"
                " birth_city: $json.birth_city || undefined,"
                " cal_type: $json.cal_type, lang: $json.lang }) }}"
            ),
            "options": {
                "timeout": 60000,
                "response": {"response": {"neverError": True, "fullResponse": True}},
            },
        },
        320,
        -140,
    ),
    node("Build Segment", "n8n-nodes-base.code", 2, {"jsCode": SEGMENT_JS}, 540, -140),
    if_node(
        "API OK?",
        "={{ $json.ok }}",
        {"type": "boolean", "operation": "true", "singleValue": True},
        True,
        760,
        -140,
    ),
    node(
        "Route Element",
        "n8n-nodes-base.switch",
        3,
        {
            "rules": {
                "values": [
                    {
                        "conditions": {
                            "options": {
                                "caseSensitive": True,
                                "leftValue": "",
                                "typeValidation": "strict",
                                "version": 2,
                            },
                            "conditions": [
                                {
                                    "id": nid(f"rule-{ko}"),
                                    "leftValue": "={{ $json.segment_element }}",
                                    "rightValue": ko,
                                    "operator": {"type": "string", "operation": "equals"},
                                }
                            ],
                            "combinator": "and",
                        },
                        "renameOutput": True,
                        "outputKey": en,
                    }
                    for ko, en, _, _ in SEGMENTS
                ]
            },
            "options": {},
        },
        980,
        -140,
    ),
]

seg_y = [-460, -240, -20, 200, 420]
for (ko, en, tag, action), y in zip(SEGMENTS, seg_y):
    nodes.append(
        node(
            f"Set Segment · {ko}",
            "n8n-nodes-base.set",
            3.4,
            {
                "mode": "manual",
                "assignments": {
                    "assignments": [
                        {"id": nid(f"a1-{ko}"), "name": "segment_tag", "value": tag, "type": "string"},
                        {"id": nid(f"a2-{ko}"), "name": "segment_action", "value": action, "type": "string"},
                    ]
                },
                "includeOtherFields": True,
                "options": {},
            },
            1200,
            y,
        )
    )

nodes += [
    node(
        "Respond",
        "n8n-nodes-base.respondToWebhook",
        1.4,
        {"respondWith": "json", "responseBody": RESPOND_SUCCESS, "options": {}},
        1440,
        -140,
    ),
    node(
        "Respond Error",
        "n8n-nodes-base.respondToWebhook",
        1.4,
        {
            "respondWith": "json",
            "responseBody": RESPOND_ERROR,
            "options": {"responseCode": 400},
        },
        320,
        200,
    ),
]

connections = {
    "CRM Webhook": {"main": [[{"node": "Normalize Input", "type": "main", "index": 0}]]},
    "Normalize Input": {"main": [[{"node": "Input Valid?", "type": "main", "index": 0}]]},
    "Input Valid?": {
        "main": [
            [{"node": "Analyze Personality", "type": "main", "index": 0}],
            [{"node": "Respond Error", "type": "main", "index": 0}],
        ]
    },
    "Analyze Personality": {"main": [[{"node": "Build Segment", "type": "main", "index": 0}]]},
    "Build Segment": {"main": [[{"node": "API OK?", "type": "main", "index": 0}]]},
    "API OK?": {
        "main": [
            [{"node": "Route Element", "type": "main", "index": 0}],
            [{"node": "Respond Error", "type": "main", "index": 0}],
        ]
    },
    "Route Element": {
        "main": [
            [{"node": f"Set Segment · {ko}", "type": "main", "index": 0}] for ko, _, _, _ in SEGMENTS
        ]
    },
}
for ko, _, _, _ in SEGMENTS:
    connections[f"Set Segment · {ko}"] = {
        "main": [[{"node": "Respond", "type": "main", "index": 0}]]
    }

workflow = {
    "name": "BujaSaju CRM — personality segment",
    "nodes": nodes,
    "connections": connections,
    "active": False,
    "settings": {"executionOrder": "v1"},
    "pinData": {},
    "meta": {"templateCredsSetupCompleted": False},
    "tags": [],
}

out = ROOT / "n8n-crm-personality-workflow.json"
out.write_text(json.dumps(workflow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("wrote", out, len(json.loads(out.read_text(encoding='utf-8'))["nodes"]), "nodes")
