"""Syntax, import and stub tests for langchain_b2agent_tool.py (no network, no key)."""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import httpx
import pytest

TEMPLATES = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TEMPLATES))

module = importlib.import_module("langchain_b2agent_tool")

OK_BODY = {
    "status": "success",
    "data": {
        "subject": {"name": "Hong Gil-dong", "birth": "1990-03-15", "gender": "남"},
        "saju_basics": {
            "ohang": {"금": 2, "목": 1, "수": 1, "화": 3, "토": 1},
            "umyang": "양",
            "ilgan": "壬 (임수 - 양수)",
            "twelve_animal": "말띠 (午)",
            "summary": "A dynamic temperament.",
        },
        "analysis": {"Overall Spending Tendencies": "Rationality and impulsiveness coexist."},
        "recommendations": ["Develop a budget plan"],
        "cautions": ["Be wary of conspicuous consumption"],
    },
    "credits_used": 500,
    "calls_remaining": 99,
    "plan_id": "api_starter29",
    "period_end": "2027-01-06 12:00:00",
}


@pytest.fixture(autouse=True)
def fake_env(monkeypatch):
    monkeypatch.setenv(module.API_KEY_ENV, "bsaju_" + "0" * 32)
    monkeypatch.setattr(module, "_transport", None)
    yield
    monkeypatch.setattr(module, "_transport", None)


def test_module_compiles():
    source = (TEMPLATES / "langchain_b2agent_tool.py").read_text(encoding="utf-8")
    compile(source, "langchain_b2agent_tool.py", "exec")


def test_tools_are_langchain_structured_tools():
    assert [tool.name for tool in module.TOOLS] == [
        "bujasaju_personality_profile",
        "bujasaju_usage",
    ]
    for tool in module.TOOLS:
        assert tool.description
        assert tool.args_schema is not None


def test_schema_has_no_key_argument():
    schema = module.personality_tool.args_schema.model_json_schema()
    assert set(schema["required"]) == {"name", "birth_date", "gender", "requirements"}
    assert "api_key" not in schema["properties"]
    assert schema["properties"]["gender"]["enum"] == ["male", "female"]
    assert schema["properties"]["lang"]["default"] == "en"


def test_profile_call_sends_api_payload(monkeypatch):
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["json"] = json.loads(request.content)
        return httpx.Response(200, json=OK_BODY)

    monkeypatch.setattr(module, "_transport", httpx.MockTransport(handler))
    raw = module.personality_tool.invoke(
        {
            "name": "Hong Gil-dong",
            "birth_date": "1990-03-15",
            "gender": "male",
            "requirements": "spending habits",
            "birth_time": "14:30",
            "birth_city": "Seoul",
        }
    )
    result = json.loads(raw)
    assert result["data"]["saju_basics"]["umyang"] == "양"
    assert seen["url"] == "https://bujasaju.net/api/personality/analyze"
    assert seen["auth"].startswith("Bearer bsaju_")
    assert seen["json"]["gender"] == "남"
    assert seen["json"]["cal_type"] == "양력"
    assert seen["json"]["birth_hour"] == "14:30"
    assert "api_key" not in seen["json"]


def test_calendar_and_lang_mapping(monkeypatch):
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["json"] = json.loads(request.content)
        return httpx.Response(200, json=OK_BODY)

    monkeypatch.setattr(module, "_transport", httpx.MockTransport(handler))
    module.personality_tool.invoke(
        {
            "name": "A",
            "birth_date": "1990-03-15",
            "gender": "female",
            "requirements": "x",
            "calendar": "lunar_leap",
            "lang": "ja",
        }
    )
    assert seen["json"]["gender"] == "여"
    assert seen["json"]["cal_type"] == "음력윤달"
    assert seen["json"]["lang"] == "ja"


def test_api_error_becomes_agent_readable_text(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"status": "error", "code": "sandbox_daily_limit", "message": "100 per day"})

    monkeypatch.setattr(module, "_transport", httpx.MockTransport(handler))
    text = module.bujasaju_personality_profile(
        name="A", birth_date="1990-03-15", gender="male", requirements="x"
    )
    assert text.startswith("ERROR:")
    assert "429" in text
    assert "$19" in text


def test_missing_key_is_explained(monkeypatch):
    monkeypatch.delenv(module.API_KEY_ENV)
    text = module.bujasaju_personality_profile(
        name="A", birth_date="1990-03-15", gender="male", requirements="x"
    )
    assert text.startswith("ERROR:")
    assert "BUJASAJU_API_KEY" in text
    assert "#sandbox" in text


def test_usage_tool(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url).endswith("/api/personality/usage")
        return httpx.Response(200, json={"status": "ok", "calls_remaining": 19})

    monkeypatch.setattr(module, "_transport", httpx.MockTransport(handler))
    assert json.loads(module.usage_tool.invoke({}))["calls_remaining"] == 19
