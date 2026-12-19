"""BujaSaju B2Agent personality & saju API — MCP server and client.

The package wraps the bujasaju.net API and exposes it to MCP clients
(Claude Desktop, Cursor, Smithery, ...):

    POST /api/personality/analyze   temperament profile (deterministic fields + LLM narrative)
    POST /api/saju/chart            four pillars chart (deterministic, no LLM)
    POST /api/saju/newyear          new-year forecast (rule engine, deterministic)
    GET  /api/personality/usage
    GET  /api/personality/plans

Free tier: no card — 100 calculations/day (chart, newyear) and 3 AI analyses/day
(analyze) trial, 3,000 calls per 30 days on real calculations.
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
