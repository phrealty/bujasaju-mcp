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

Get a free 20-call key (email only, no card):
https://bujasaju.net/en/api-personality.html#sandbox
"""

import os
import sys

# Allow `python server.py` from a clone without installing the package.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bujasaju_mcp.server import main  # noqa: E402

if __name__ == "__main__":
    main()
