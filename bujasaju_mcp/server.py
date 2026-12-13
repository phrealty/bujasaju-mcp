"""MCP server exposing the BujaSaju personality API.

Run it over stdio (Claude Desktop, Cursor, MCP Inspector, any MCP client):

    BUJASAJU_API_KEY=bsaju_... python server.py

Tools
    analyze_personality  five-element profile + requirement-specific analysis
    get_api_usage        calls and credits left on the key (free)
    list_api_plans       public price list (no key needed)

The API key is read from the environment and is deliberately not a tool
argument, so it never appears in an agent transcript.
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
The BujaSaju API turns a birth date (and optionally a birth time and city)
into a temperament profile returned as JSON.

What is deterministic: the computed fields — five-element ratios (ohang),
yin/yang tendency (umyang), day master (ilgan) and twelve-animal group
(twelve_animal) — are the same for the same birth data.
What is generated: summary, analysis, recommendations and cautions are written
by an LLM for each request, so their wording varies between calls.
Build segments, sorting and filters on the computed fields only.

One call costs one "call" (500 credits); every 100 characters of
requirements adds 100 credits. A free 20-call trial key (7 days, 5 calls a
day, no card) is issued in about five seconds at
https://bujasaju.net/en/api-personality.html#sandbox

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


# Every tool reaches bujasaju.net over HTTPS. All three are read-only: they
# send birth data for analysis or read the price list and usage counters, and
# none of them changes anything the caller owns on the server. The same input
# gives the same computed fields, so repeats are idempotent; ``analyze_personality``
# does spend one call per request, which the description states.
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
    calls_remaining. One call is billed.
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


@mcp.tool(title="Get API usage", annotations=READ_ONLY_OPEN_WORLD)
def get_api_usage() -> dict[str, Any]:
    """Check the credits and calls left on the API key. Free — costs no credits."""
    try:
        return _get_client().usage()
    except BujasajuError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool(title="List API plans", annotations=READ_ONLY_OPEN_WORLD)
def list_api_plans() -> dict[str, Any]:
    """List the public plans and prices. No API key needed."""
    try:
        return _get_client().plans()
    except BujasajuError as exc:
        raise ToolError(str(exc)) from exc


def main() -> None:
    """Run the MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
