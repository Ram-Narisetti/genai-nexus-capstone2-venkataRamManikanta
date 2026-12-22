"""Entry point for the Veldra Ops MCP server (run with: python -m server)."""
from mcp.server.fastmcp import FastMCP

from server.resources import register_resources_and_prompts
from server.tools import register_read_tools
from server.tools_actions import register_action_tools
from server.tools_meta import register_meta_tools

mcp = FastMCP("veldra-ops-server")
register_read_tools(mcp)
register_meta_tools(mcp)
register_action_tools(mcp)
register_resources_and_prompts(mcp)


def main() -> None:
    """Start the MCP server over STDIO transport."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
