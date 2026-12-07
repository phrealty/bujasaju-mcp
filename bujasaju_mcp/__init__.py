"""BujaSaju personality API — MCP server and client.

The package wraps ``POST https://bujasaju.net/api/personality/analyze`` and
exposes it to MCP clients (Claude Desktop, Cursor, Smithery, ...).
"""

from .client import (
    BujasajuClient,
    BujasajuError,
    analyze_personality,
    get_usage,
    list_plans,
)

__all__ = [
    "BujasajuClient",
    "BujasajuError",
    "analyze_personality",
    "get_usage",
    "list_plans",
]

__version__ = "0.1.0"
