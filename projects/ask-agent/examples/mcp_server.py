"""A tiny MCP server to try a bundle's `[[mcp_servers]]` entry against, and to test with. It makes no network calls.

    uv run python examples/mcp_server.py --port 8101

The demo bundle's profile points at http://127.0.0.1:8101/mcp (and skips it quietly when nothing listens there).
"""

import argparse
import asyncio

import uvicorn
from mcp.server.mcpserver import MCPServer

def create_app():
    """A fresh app each time: the MCP session manager of one app can only be started once."""
    server = MCPServer("demo")

    @server.tool()
    def shout(text: str) -> str:
        """Repeat the text in capital letters."""
        return text.upper()

    @server.tool()
    async def slow(seconds: float) -> str:
        """Wait for this many seconds, then say so. Used to test the time limit."""
        await asyncio.sleep(seconds)
        return f"waited {seconds} seconds"

    return server.streamable_http_app()  # served at /mcp


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8101)
    uvicorn.run(create_app(), host="127.0.0.1", port=parser.parse_args().port)
