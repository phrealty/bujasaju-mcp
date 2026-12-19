"""BujaSaju B2Agent personality & saju API — MCP server and client.

The package wraps the bujasaju.net API and exposes it to MCP clients
(Claude Desktop, Cursor, Smithery, ...):

    POST /api/personality/analyze   temperament profile (deterministic fields + LLM narrative)
    POST /api/saju/chart            four pillars chart (deterministic, no LLM)
    POST /api/saju/newyear          new-year forecast (rule engine, deterministic)
    GET  /api/personality/usage
    GET  /api/personality/plans

Free taste: no card — 7 days, 35 calls in total (5/day; chart, newyear and
analyze all count), AI personality analysis (analyze) 2/day and 5 in total.
One free key per IP and email (no re-issue after expiry).
"""

from .client import (
    __version__,
    BujasajuClient,
    BujasajuError,
    analyze_personality,
    chart,
    get_usage,
    list_plans,
    newyear,
)

__all__ = [
    "__version__",
    "BujasajuClient",
    "BujasajuError",
    "analyze_personality",
    "chart",
    "newyear",
    "get_usage",
    "list_plans",
]
