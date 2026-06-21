"""Tiny real MCP stdio server used by the McpUpstreamClient integration test.

Not a test module (no `test_` prefix) — pytest does not collect it. It is launched
as a subprocess by tests/upstream/test_client.py to exercise the real transport.
"""
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("echo")


@mcp.tool()
def list_things(n: int) -> str:
    return f"things:{n}"


@mcp.tool()
def shout(text: str) -> str:
    return text.upper()


if __name__ == "__main__":
    mcp.run()
