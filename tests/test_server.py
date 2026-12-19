"""Tests for the MCP surface: tool list, schemas, and tool calls."""

from __future__ import annotations

import asyncio
import json

import pytest

from bujasaju_mcp import server as server_module
from bujasaju_mcp.client import BujasajuError
from bujasaju_mcp.server import INSTRUCTIONS, mcp


def run(coro):
    return asyncio.run(coro)


def list_tools():
    return run(mcp.list_tools())


def call(name: str, arguments: dict):
    return run(mcp.call_tool(name, arguments))


def test_tools_are_registered():
    tools = {tool.name: tool for tool in list_tools()}
    assert set(tools) == {
        "analyze_personality", "chart", "newyear", "get_api_usage", "list_api_plans",
    }
    for tool in tools.values():
        assert tool.description and len(tool.description) > 20


def test_analyze_schema_matches_the_api():
    tool = {t.name: t for t in list_tools()}["analyze_personality"]
    schema = tool.inputSchema
    assert schema["required"] == ["name", "birth_date", "gender", "requirements"]
    properties = schema["properties"]
    assert set(properties) == {
        "name", "birth_date", "gender", "requirements",
        "birth_time", "birth_city", "calendar", "lang",
    }
    assert "api_key" not in properties, "the key must come from the environment, not the tool call"
    assert properties["calendar"]["default"] == "solar"
    assert properties["lang"]["default"] == "en"
    assert all(prop.get("description") for prop in properties.values())


def test_chart_and_newyear_schemas_match_the_api():
    tools = {t.name: t for t in list_tools()}
    chart = tools["chart"].inputSchema
    assert chart["required"] == ["birth_date"]
    assert set(chart["properties"]) == {
        "birth_date", "birth_time", "gender", "birth_city",
        "calendar", "target_year", "lang", "use_eot",
    }
    assert chart["properties"]["calendar"]["default"] == "solar"
    assert chart["properties"]["lang"]["default"] == "en"
    assert chart["properties"]["target_year"]["default"] == 2027
    assert "api_key" not in chart["properties"]
    newyear = tools["newyear"].inputSchema
    assert newyear["required"] == ["birth_date"]
    assert set(newyear["properties"]) == {
        "birth_date", "birth_time", "gender", "birth_city",
        "calendar", "target_year", "lang", "use_eot",
    }
    assert all(prop.get("description") for prop in chart["properties"].values())
    assert all(prop.get("description") for prop in newyear["properties"].values())


def test_every_tool_declares_the_four_annotations():
    """Directories and clients read these hints from tools/list; they must be booleans."""
    expected = {
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    }
    for tool in list_tools():
        assert tool.annotations is not None, f"{tool.name} has no annotations"
        declared = tool.annotations.model_dump(exclude_none=True)
        for key, value in expected.items():
            assert declared.get(key) is value, f"{tool.name}.{key} must be {value}, got {declared.get(key)!r}"
        # The hints have to reach the client as JSON booleans, not strings.
        wire = json.loads(json.dumps(declared))
        for key, value in expected.items():
            assert wire[key] is value, f"{tool.name}.{key} is not a JSON boolean on the wire"


def test_instructions_state_what_is_deterministic():
    assert "deterministic" in INSTRUCTIONS
    assert "reference only" in INSTRUCTIONS
    assert "api-personality.html#sandbox" in INSTRUCTIONS


class FakeClient:
    def __init__(self, *, error: Exception | None = None):
        self.error = error
        self.calls: list[tuple[str, dict]] = []

    def _maybe_raise(self):
        if self.error:
            raise self.error

    def analyze(self, **kwargs):
        self.calls.append(("analyze", kwargs))
        self._maybe_raise()
        return {"status": "success", "data": {"saju_basics": {"umyang": "양"}}, "credits_used": 500}

    def chart(self, **kwargs):
        self.calls.append(("chart", kwargs))
        self._maybe_raise()
        return {"status": "success", "data": {"pillars": {"year": {"pillar": "임신"}}}, "credits_used": 100}

    def newyear(self, **kwargs):
        self.calls.append(("newyear", kwargs))
        self._maybe_raise()
        return {"status": "success", "data": {"summary": {"year_score": 70}}, "credits_used": 500}

    def usage(self):
        self.calls.append(("usage", {}))
        self._maybe_raise()
        return {"status": "ok", "calls_remaining": 19}

    def plans(self):
        self.calls.append(("plans", {}))
        self._maybe_raise()
        return {"status": "ok", "plans": []}


@pytest.fixture()
def fake(monkeypatch):
    def install(**kwargs) -> FakeClient:
        client = FakeClient(**kwargs)
        monkeypatch.setattr(server_module, "_client", client)
        return client

    yield install
    monkeypatch.setattr(server_module, "_client", None)


def test_analyze_tool_passes_arguments_through(fake):
    client = fake()
    content, structured = call(
        "analyze_personality",
        {
            "name": "Hong Gil-dong",
            "birth_date": "1990-03-15",
            "gender": "male",
            "requirements": "spending habits",
            "birth_time": "14:30",
            "birth_city": "Seoul",
        },
    )
    assert client.calls[0][0] == "analyze"
    kwargs = client.calls[0][1]
    assert kwargs["birth_time"] == "14:30"
    assert kwargs["birth_city"] == "Seoul"
    assert structured["status"] == "success"
    assert "양" in content[0].text


def test_chart_tool_passes_arguments_through(fake):
    client = fake()
    content, structured = call(
        "chart",
        {
            "birth_date": "1992-07-08",
            "birth_time": "06:40",
            "gender": "female",
            "birth_city": "Busan",
            "target_year": 2028,
            "lang": "ko",
            "use_eot": False,
        },
    )
    assert client.calls[0][0] == "chart"
    kwargs = client.calls[0][1]
    assert kwargs["birth_time"] == "06:40"
    assert kwargs["birth_city"] == "Busan"
    assert kwargs["target_year"] == 2028
    assert kwargs["lang"] == "ko"
    assert kwargs["use_eot"] is False
    assert structured["status"] == "success"
    assert "임신" in content[0].text


def test_newyear_tool_passes_arguments_through(fake):
    client = fake()
    content, structured = call(
        "newyear",
        {"birth_date": "1992-07-08", "target_year": 2027, "lang": "en"},
    )
    assert client.calls[0][0] == "newyear"
    assert client.calls[0][1]["target_year"] == 2027
    assert structured["data"]["summary"]["year_score"] == 70


def test_chart_tool_reports_bad_arguments_as_tool_errors(monkeypatch):
    import httpx

    from bujasaju_mcp.client import BujasajuClient
    from mcp.server.fastmcp.exceptions import ToolError

    client = BujasajuClient(
        api_key="bsaju_" + "0" * 32,
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={})),
    )
    monkeypatch.setattr(server_module, "_client", client)
    with pytest.raises(ToolError) as info:
        call("chart", {"birth_date": "15/03/1990"})
    assert "birth_date" in str(info.value)


def test_analyze_tool_reports_api_errors_as_tool_errors(fake):
    fake(error=BujasajuError("No key.", code="missing_api_key", hint="https://x/sandbox"))
    with pytest.raises(Exception) as info:
        call(
            "analyze_personality",
            {"name": "A", "birth_date": "1990-03-15", "gender": "male", "requirements": "x"},
        )
    assert "missing_api_key" in str(info.value)


def test_usage_and_plans_tools(fake):
    client = fake()
    _, usage = call("get_api_usage", {})
    _, plans = call("list_api_plans", {})
    assert usage["calls_remaining"] == 19
    assert plans["plans"] == []
    assert [name for name, _ in client.calls] == ["usage", "plans"]


def test_bad_arguments_raise_tool_error(monkeypatch):
    import httpx

    from bujasaju_mcp.client import BujasajuClient
    from mcp.server.fastmcp.exceptions import ToolError

    client = BujasajuClient(
        api_key="bsaju_" + "0" * 32,
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={})),
    )
    monkeypatch.setattr(server_module, "_client", client)
    with pytest.raises(ToolError) as info:
        call(
            "analyze_personality",
            {"name": "A", "birth_date": "15/03/1990", "gender": "male", "requirements": "x"},
        )
    assert "birth_date" in str(info.value)


def test_structured_content_is_json_serialisable(fake):
    fake()
    content, structured = call("get_api_usage", {})
    json.dumps(structured)
    assert json.loads(content[0].text) == structured
