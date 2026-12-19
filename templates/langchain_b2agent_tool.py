"""LangChain / LangGraph tool for the BujaSaju personality API.

Copy this file into your project, set ``BUJASAJU_API_KEY`` and pass the tools to
any agent:

    from langchain_b2agent_tool import TOOLS
    from langgraph.prebuilt import create_react_agent

    agent = create_react_agent("anthropic:claude-sonnet-4-5", TOOLS)

    agent.invoke({"messages": [("user",
        "Profile a customer born 1990-03-15, male, in Seoul, for spending habits "
        "and price sensitivity, then suggest how to write the first email.")]})

Tools
    bujasaju_personality_profile  five-element profile + requirement-specific analysis
    bujasaju_usage                calls and credits left (free)

Install
    pip install langchain-core httpx

Get a free taste key (email only, no card, ~5 seconds; 7 days · 35 calls total · 5/day · AI analyses 2/day and 5 total · one key per IP and email):
    https://bujasaju.net/en/api-personality.html#sandbox

Two rules this file follows on purpose:

* The API key is read from the environment, never from a tool argument, so it
  cannot end up in a prompt, a transcript or a trace.
* Errors come back as text beginning with ``ERROR:`` instead of exceptions, so
  the agent can read the reason (401, 429, bad date) and correct itself.

Results are for reference. Computed fields (ohang, umyang, ilgan,
twelve_animal) are the same for the same birth data; summary, analysis,
recommendations and cautions are LLM-written per request and vary in wording.
"""

from __future__ import annotations

import json
import os
from typing import Any, Literal

import httpx
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

ANALYZE_URL = "https://bujasaju.net/api/personality/analyze"
USAGE_URL = "https://bujasaju.net/api/personality/usage"
API_KEY_ENV = "BUJASAJU_API_KEY"
TIMEOUT = 60.0

FREE_KEY_URL = "https://bujasaju.net/en/api-personality.html#sandbox"
PRICING_URL = "https://bujasaju.net/en/api-personality.html#pricing"

#: Tests swap this for ``httpx.MockTransport``. Leave it as None in production.
_transport: httpx.BaseTransport | None = None


class PersonalityProfileInput(BaseModel):
    """Arguments for :func:`bujasaju_personality_profile`."""

    name: str = Field(description="Name or label of the person being profiled.")
    birth_date: str = Field(description="Date of birth, YYYY-MM-DD.")
    gender: Literal["male", "female"] = Field(description="'male' or 'female'.")
    requirements: str = Field(
        description=(
            "What to analyse, in the response language. Be specific, e.g. "
            "'spending habits, price sensitivity and impulse buying' or "
            "'top 5 career aptitudes and leadership style'. "
            "Each 100 characters adds 100 credits."
        )
    )
    birth_time: str | None = Field(
        default=None,
        description=(
            "Time of birth as HH:MM (24h). A two-hour label such as '오시' is read "
            "as the middle of the block. Use None when unknown."
        ),
    )
    birth_city: str | None = Field(
        default=None,
        description="City of birth (e.g. 'Seoul', 'Busan', 'Tokyo'); used for the true-solar-time correction.",
    )
    calendar: Literal["solar", "lunar", "lunar_leap"] = Field(
        default="solar", description="Calendar of birth_date."
    )
    lang: Literal["ko", "en", "ja", "zh", "es"] = Field(
        default="en", description="Response language."
    )


class UsageInput(BaseModel):
    """No arguments. Kept so the tool schema is explicit."""


def _api_key() -> str:
    key = os.environ.get(API_KEY_ENV, "").strip()
    if not key:
        raise RuntimeError(
            "BUJASAJU_API_KEY is not set. Get a free taste key (email only, no card; 7 days · 35 calls · 5/day · AI analyses 2/day and 5 total · one per IP and email): "
            f"{FREE_KEY_URL}"
        )
    return key


def _post(url: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    headers = {
        "Authorization": f"Bearer {_api_key()}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "bujasaju-langchain/0.1.0 (+https://bujasaju.net)",
    }
    with httpx.Client(timeout=TIMEOUT, transport=_transport) as client:
        response = client.request("POST" if payload is not None else "GET", url, headers=headers, json=payload)

    try:
        body = response.json()
    except ValueError:
        raise RuntimeError(f"HTTP {response.status_code}: {response.text[:200]}") from None

    if response.status_code >= 400 or body.get("status") == "error":
        raise RuntimeError(
            f"HTTP {response.status_code} {body.get('code', '')}: {body.get('message', 'request failed')}"
        )
    return body


def _hint(message: str) -> str:
    lowered = message.lower()
    if "401" in message or "api_key" in lowered:
        return f" Get or reset a key here: {FREE_KEY_URL}"
    if "429" in message or "402" in message:
        return f" Plans are $19 / 30 days: {PRICING_URL}"
    return ""


def bujasaju_personality_profile(
    name: str,
    birth_date: str,
    gender: str,
    requirements: str,
    birth_time: str | None = None,
    birth_city: str | None = None,
    calendar: str = "solar",
    lang: str = "en",
) -> str:
    """Profile a person's temperament and return it as JSON.

    Returns data.saju_basics (ohang, umyang, ilgan, twelve_animal, summary),
    data.analysis (keys generated for `requirements`), recommendations and
    cautions, plus credits_used and calls_remaining. One call is billed.
    """
    payload = {
        "name": name.strip(),
        "birth": birth_date.strip(),
        "gender": {"male": "남", "female": "여"}.get(gender, gender),
        "requirements": requirements.strip(),
        "cal_type": {"solar": "양력", "lunar": "음력", "lunar_leap": "음력윤달"}.get(calendar, calendar),
        "lang": lang,
    }
    if birth_time:
        payload["birth_hour"] = birth_time.strip()
    if birth_city:
        payload["birth_city"] = birth_city.strip()

    try:
        return json.dumps(_post(ANALYZE_URL, payload), ensure_ascii=False)
    except (RuntimeError, httpx.HTTPError) as exc:
        return f"ERROR: {exc}{_hint(str(exc))}"


def bujasaju_usage() -> str:
    """Return the calls and credits left on the API key. Free — costs no credits."""
    try:
        return json.dumps(_post(USAGE_URL), ensure_ascii=False)
    except (RuntimeError, httpx.HTTPError) as exc:
        return f"ERROR: {exc}{_hint(str(exc))}"


personality_tool = StructuredTool.from_function(
    func=bujasaju_personality_profile,
    name="bujasaju_personality_profile",
    description=(
        "Profile a person's temperament from their birth data and return JSON: "
        "five-element ratios, yin/yang, day master, twelve-animal group, an analysis "
        "written for the given requirements, recommendations and cautions. "
        "Computed fields are the same for the same birth data; sentences are generated "
        "per call. One call is billed — do not call it in a loop. "
        "Results are for reference and must not be the sole basis for hiring, credit, "
        "insurance or medical decisions."
    ),
    args_schema=PersonalityProfileInput,
)

usage_tool = StructuredTool.from_function(
    func=bujasaju_usage,
    name="bujasaju_usage",
    description="Check the calls and credits left on the BujaSaju API key. Free.",
    args_schema=UsageInput,
)

TOOLS = [personality_tool, usage_tool]


if __name__ == "__main__":
    # Prints the schema an agent sees. No call is made and no key is needed.
    for tool in TOOLS:
        print(f"{tool.name}: {tool.description.splitlines()[0]}")
        print(json.dumps(tool.args_schema.model_json_schema(), indent=2, ensure_ascii=False))
        print()
    print("Set BUJASAJU_API_KEY, then invoke:")
    print('  personality_tool.invoke({"name": "Hong Gil-dong", "birth_date": "1990-03-15",')
    print('      "gender": "male", "requirements": "spending habits and price sensitivity"})')
