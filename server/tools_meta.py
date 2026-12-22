"""Read-only MCP tools for on-call roster, employees, freezes, and approvals."""
from typing import Any

from mcp.server.fastmcp import FastMCP

from server.tools import READ_ONLY, backend, safe_call


def register_meta_tools(mcp: FastMCP) -> None:
    """Register people, shift roster, change freeze, and approval read tools."""

    @mcp.tool(annotations=READ_ONLY)
    def get_on_call(at: str | None = None) -> Any:
        """Return the on-call engineer and incident lead on shift at a UTC time (default: now)."""
        return safe_call(backend.get_on_call, at=at)

    @mcp.tool(annotations=READ_ONLY)
    def get_roster(day: str | None = None) -> Any:
        """List all shifts overlapping a UTC day (default: today)."""
        return safe_call(backend.get_roster, day=day)

    @mcp.tool(annotations=READ_ONLY)
    def get_employee(employee_id: str) -> Any:
        """Get one employee by ID and whether they are on call or incident lead now."""
        return safe_call(backend.get_employee, employee_id=employee_id)

    @mcp.tool(annotations=READ_ONLY)
    def find_employee(name: str | None = None, team: str | None = None) -> Any:
        """Search employees by name or team (case-insensitive)."""
        return safe_call(backend.find_employee, name=name, team=team)

    @mcp.tool(annotations=READ_ONLY)
    def get_change_freeze(at: str | None = None) -> Any:
        """Check whether a production change freeze is active at a UTC time (default: now)."""
        return safe_call(backend.get_change_freeze, at=at)

    @mcp.tool(annotations=READ_ONLY)
    def list_change_freezes() -> Any:
        """List the full production change freeze calendar."""
        return safe_call(backend.list_change_freezes)

    @mcp.tool(annotations=READ_ONLY)
    def get_approval(approval_id: str) -> Any:
        """Get one approval request (pending, granted, or rejected) by ID."""
        return safe_call(backend.get_approval, approval_id=approval_id)

    @mcp.tool(annotations=READ_ONLY)
    def list_approvals(status: str | None = None, service: str | None = None, hours: int = 24) -> Any:
        """List recent approval requests filtered by status or service."""
        return safe_call(backend.list_approvals, status=status, service=service, hours=hours)
