#!/usr/bin/env python3
"""Entry point for the BujaSaju MCP server.

    BUJASAJU_API_KEY=bsaju_... python server.py

Claude Desktop / Cursor (claude_desktop_config.json):

    {
      "mcpServers": {
        "bujasaju": {
          "command": "python3",
          "args": ["/absolute/path/to/server.py"],
          "env": { "BUJASAJU_API_KEY": "bsaju_..." }
        }
      }
    }

Get a free taste key (email only, no card; 7 days · 35 calls · 5/day · 2 AI analyses/day · 5 total · one per IP & email):
https://bujasaju.net/en/api-personality.html#sandbox
"""

import os
import sys

# Allow `python server.py` from a clone without installing the package.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bujasaju_mcp.server import main  # noqa: E402

if __name__ == "__main__":
    main()
