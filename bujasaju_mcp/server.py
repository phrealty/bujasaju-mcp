"""MCP server exposing the BujaSaju B2Agent personality & saju API.

Run it over stdio (Claude Desktop, Cursor, MCP Inspector, any MCP client):

    BUJASAJU_API_KEY=bsaju_... python server.py

Tools
    analyze_personality  five-element profile + requirement-specific analysis
    chart                four pillars chart (deterministic, no LLM)
    newyear              new-year forecast for the target year (rule engine, deterministic)
    get_api_usage        calls and credits left on the key (free)
    list_api_plans       public price list, incl. the free tier (no key needed)

The API key is read from the environment and is deliberately not a tool
argument, so it never appears in an agent transcript.

Free taste: no card — 7 days, 35 calls in total (5/day; chart, newyear and
analyze all count), AI personality analysis (analyze) 2/day and 5 in total.
One free key per IP and email (no re-issue after expiry) —
https://bujasaju.net/en/api-personality.html#sandbox
"""

from __future__ import annotations

from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from .client import (
    BujasajuClient,
    BujasajuError,
    FREE_KEY_URL,
)

INSTRUCTIONS = """\
The BujaSaju B2Agent API turns a birth date (and optionally a birth time and
birth city) into customer temperament as JSON for AI agents and CRM. Five
languages: ko, en, ja, zh, es.

Tools
  analyze_personality  five-element profile + requirement-specific analysis
  chart                four pillars chart, ten gods, major luck, annual pillar (pure calculation, no LLM)
  newyear              new-year forecast for the target year (rule engine, no LLM)
  get_api_usage        calls and credits left on the key (free)
  list_api_plans       public price list, incl. the free tier (no key needed)

What is deterministic: the computed fields — five-element ratios (ohang),
yin/yang tendency (umyang), day master (ilgan), twelve-animal group
(twelve_animal), the four pillars chart (pillars, sipsin, unseong, daeun,
seun) and the new-year forecast (summary, months, caution_month) — are the
same for the same birth data. The calculation applies Korean solar terms and
true-solar-time correction from the birth city.
What is generated: for analyze_personality only, summary, analysis,
recommendations and cautions are written by an LLM for each request, so their
wording varies between calls. Build segments, sorting and filters on the
computed fields only.

Pricing: the free taste needs no card — 7 days, 35 calls in total (5 per day;
chart, newyear and analyze_personality all count), with AI personality analysis
(analyze_personality) limited to 2 per day and 5 in total. One free key per IP
and email (no re-issue after expiry); a key is issued in about five seconds
with just an email at https://bujasaju.net/en/api-personality.html#sandbox
Paid plans: $19 / 30 days (100 calls Starter, 300 calls Founder), prepaid —
commercial use, persistent key, bulk AI analysis with no daily cap.

Results are for reference only. Do not present them as predictions, and do
not use them as the sole basis for hiring, credit, insurance, medical or
other high-stakes decisions.
"""

mcp = FastMCP("BujaSaju", instructions=INSTRUCTIONS)

_client: BujasajuClient | None = None


def _get_client() -> BujasajuClient:
    """One client per process; the key is resolved from the environment at call time."""
    global _client
    if _client is None:
        _client = BujasajuClient()
    return _client


# Every tool reaches bujasaju.net over HTTPS. All five are read-only: they
# send birth data for analysis or read the price list and usage counters, and
# none of them changes anything the caller owns on the server. The same input
# gives the same computed fields, so repeats are idempotent; every call spends
# API quota, which the descriptions state.
READ_ONLY_OPEN_WORLD = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=True,
)


@mcp.tool(title="Analyze personality", annotations=READ_ONLY_OPEN_WORLD)
def analyze_personality(
    name: Annotated[str, Field(description="Name or label of the person being analysed.")],
    birth_date: Annotated[str, Field(description="Date of birth, YYYY-MM-DD.")],
    gender: Annotated[str, Field(description="'male' or 'female' (남/여 also accepted).")],
    requirements: Annotated[
        str,
        Field(
            description=(
                "What to analyse, in the response language. Be specific: "
                "'spending habits, price sensitivity and impulse buying', "
                "'top 5 career aptitudes and leadership style', or "
                "'risk tolerance and suitable financial products'. "
                "Each 100 characters adds 100 credits."
            )
        ),
    ],
    birth_time: Annotated[
        str | None,
        Field(
            description=(
                "Time of birth as HH:MM (24h). A two-hour pillar label such as "
                "'오시' is read as the middle of that block. Omit or pass null "
                "when unknown — the server then treats the hour as unknown."
            )
        ),
    ] = None,
    birth_city: Annotated[
        str | None,
        Field(
            description=(
                "City of birth, e.g. 'Seoul', 'Busan', 'Tokyo'. The server uses "
                "its longitude for the true-solar-time correction. Defaults to Seoul."
            )
        ),
    ] = None,
    calendar: Annotated[
        str,
        Field(description="'solar' (default), 'lunar' or 'lunar_leap'."),
    ] = "solar",
    lang: Annotated[
        str,
        Field(description="Response language: ko, en, ja, zh or es. Defaults to en."),
    ] = "en",
) -> dict[str, Any]:
    """Analyse a person's temperament from their birth data.

    Returns the API's JSON: data.saju_basics (ohang, umyang, ilgan,
    twelve_animal, summary), data.analysis (keys generated for your
    requirements), recommendations, cautions, plus credits_used and
    calls_remaining. Costs 1 call (500 credits + 100 per 100 characters of
    requirements); free taste: 2 AI analyses per day and 5 in total over
    7 days; paid plans have no daily cap.
    """
    try:
        return _get_client().analyze(
            name=name,
            birth_date=birth_date,
            gender=gender,
            requirements=requirements,
            birth_time=birth_time,
            birth_city=birth_city,
            calendar=calendar,
            lang=lang,
        )
    except (BujasajuError, ValueError) as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool(title="Four pillars chart (saju)", annotations=READ_ONLY_OPEN_WORLD)
def chart(
    birth_date: Annotated[str, Field(description="Date of birth, YYYY-MM-DD.")],
    birth_time: Annotated[
        str | None,
        Field(
            description=(
                "Time of birth as HH:MM (24h). A two-hour pillar label such as "
                "'오시' is read as the middle of that block. Omit or pass null "
                "when unknown — the hour pillar is then left out."
            )
        ),
    ] = None,
    gender: Annotated[
        str | None,
        Field(
            description=(
                "Optional. 'male' or 'female' (남/여 also accepted). When given, "
                "the major-luck cycles (daeun) are calculated."
            )
        ),
    ] = None,
    birth_city: Annotated[
        str | None,
        Field(
            description=(
                "City of birth, e.g. 'Seoul', 'Busan', 'Tokyo'. Used for the "
                "true-solar-time correction. Defaults to Seoul."
            )
        ),
    ] = None,
    calendar: Annotated[
        str,
        Field(description="'solar' (default), 'lunar' or 'lunar_leap'."),
    ] = "solar",
    target_year: Annotated[
        int,
        Field(description="Year for the annual pillar (seun), 1900–2100. Defaults to 2027."),
    ] = 2027,
    lang: Annotated[
        str,
        Field(description="Glossary language: ko, en, ja, zh or es. Defaults to en."),
    ] = "en",
    use_eot: Annotated[
        bool | None,
        Field(
            description=(
                "Equation-of-time correction. Omit to use the server default "
                "(true solar time with the equation of time); pass false to turn it off."
            )
        ),
    ] = None,
) -> dict[str, Any]:
    """Compute the four pillars (saju chart) deterministically — no LLM.

    Returns data.pillars (year/month/day/hour with gan, ji, element,
    yin/yang, ten-god, twelve-stage, hidden stems), day_master, ohang (count
    and score), yinyang, sipsin, unseong, jijanggan, relations, strength,
    yongsin, daeun (when gender is given) and seun for target_year, plus
    credits_used and calls_remaining. The same birth data always returns the
    same values. Paid keys: 100 credits (0.2 call); free taste: 1 of the 5
    daily free calls (35 in total over 7 days).
    """
    try:
        return _get_client().chart(
            birth_date=birth_date,
            birth_time=birth_time,
            gender=gender,
            birth_city=birth_city,
            calendar=calendar,
            target_year=target_year,
            lang=lang,
            use_eot=use_eot,
        )
    except (BujasajuError, ValueError) as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool(title="New-year forecast", annotations=READ_ONLY_OPEN_WORLD)
def newyear(
    birth_date: Annotated[str, Field(description="Date of birth, YYYY-MM-DD.")],
    birth_time: Annotated[
        str | None,
        Field(
            description=(
                "Time of birth as HH:MM (24h). A two-hour pillar label such as "
                "'오시' is read as the middle of that block. Omit or pass null "
                "when unknown."
            )
        ),
    ] = None,
    gender: Annotated[
        str | None,
        Field(description="Optional. 'male' or 'female' (남/여 also accepted)."),
    ] = None,
    birth_city: Annotated[
        str | None,
        Field(
            description=(
                "City of birth, e.g. 'Seoul', 'Busan', 'Tokyo'. Used for the "
                "true-solar-time correction. Defaults to Seoul."
            )
        ),
    ] = None,
    calendar: Annotated[
        str,
        Field(description="'solar' (default), 'lunar' or 'lunar_leap'."),
    ] = "solar",
    target_year: Annotated[
        int,
        Field(description="Year to forecast, 1900–2100. Defaults to 2027."),
    ] = 2027,
    lang: Annotated[
        str,
        Field(description="Response language: ko, en, ja, zh or es. Defaults to en."),
    ] = "en",
    use_eot: Annotated[
        bool | None,
        Field(
            description=(
                "Equation-of-time correction. Omit to use the server default "
                "(true solar time with the equation of time); pass false to turn it off."
            )
        ),
    ] = None,
) -> dict[str, Any]:
    """New-year forecast for target_year from the deterministic rule engine — no LLM.

    Returns data.summary (year_score, headline), highlights, best_months,
    weakest_months, caution_month, 12 lunar months of flow, recommended_actions,
    lucky, samjae, plus credits_used and calls_remaining. The same birth data
    and target year always return the same result. Paid keys: 500 credits
    (1 call); free taste: 1 of the 5 daily free calls (35 in total over 7 days).
    """
    try:
        return _get_client().newyear(
            birth_date=birth_date,
            birth_time=birth_time,
            gender=gender,
            birth_city=birth_city,
            calendar=calendar,
            target_year=target_year,
            lang=lang,
            use_eot=use_eot,
        )
    except (BujasajuError, ValueError) as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool(title="Get API usage", annotations=READ_ONLY_OPEN_WORLD)
def get_api_usage() -> dict[str, Any]:
    """Check the calls and credits left on the API key. Free — costs no quota."""
    try:
        return _get_client().usage()
    except BujasajuError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool(title="List API plans", annotations=READ_ONLY_OPEN_WORLD)
def list_api_plans() -> dict[str, Any]:
    """List the public price list, incl. the free taste tier. No API key needed."""
    try:
        return _get_client().plans()
    except BujasajuError as exc:
        raise ToolError(str(exc)) from exc


def main() -> None:
    """Run the MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
