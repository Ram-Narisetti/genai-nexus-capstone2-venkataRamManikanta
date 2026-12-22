"""MCP resources for Veldra policies/runbooks and reusable incident prompts."""
from pathlib import Path

from mcp.server.fastmcp import FastMCP

DOCS_DIR = Path(__file__).resolve().parents[1] / "data" / "docs"


def _read_doc(filename: str) -> str:
    """Read a supplied markdown policy or runbook document from data/docs/."""
    path = DOCS_DIR / filename
    if not path.exists():
        return f"Document not found: {filename}"
    return path.read_text(encoding="utf-8")


def register_resources_and_prompts(mcp: FastMCP) -> None:
    """Expose incident policies, runbooks, and an incident summary prompt."""

    @mcp.resource("veldra://docs/incident-policy")
    def incident_policy() -> str:
        """Incident severity (Sev 1-3), response, status, and paging policy."""
        return _read_doc("incident_severity_and_response_policy.md")

    @mcp.resource("veldra://docs/change-policy")
    def change_policy() -> str:
        """Production change authorization, approval, freeze, and staging policy."""
        return _read_doc("production_change_policy.md")

    @mcp.resource("veldra://docs/runbook-checkout")
    def runbook_checkout() -> str:
        """Runbook for diagnosing and fixing checkout latency and error alerts."""
        return _read_doc("runbook_checkout.md")

    @mcp.resource("veldra://docs/runbook-payments")
    def runbook_payments() -> str:
        """Runbook for diagnosing and fixing payments issues and deadlocks."""
        return _read_doc("runbook_payments.md")

    @mcp.prompt()
    def incident_summary(incident_id: str) -> str:
        """Draft a clear, policy-compliant summary for a given incident ID."""
        return (
            f"Inspect incident {incident_id} using get_incident and related tools. "
            "Report: (1) severity based on the last 5-minute metrics, "
            "(2) root cause service and deployment ID if any, "
            "(3) current status and any pending approval or change freeze block, and "
            "(4) the safest next action following Veldra policies."
        )
