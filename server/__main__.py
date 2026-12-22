"""Entry point for the Veldra Ops MCP server (run with: python -m server)."""
from mcp.server.fastmcp import FastMCP

from server.tools import register_read_tools

mcp = FastMCP("veldra-ops-server")
register_read_tools(mcp)


def main() -> None:
    """Start the MCP server over STDIO transport."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
