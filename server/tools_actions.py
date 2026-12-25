"""Write and destructive MCP tools wrapping Veldra's backend.py."""
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from server.tools import backend, safe_call

WRITE_SAFE = ToolAnnotations(readOnlyHint=False, destructiveHint=False)
DESTRUCTIVE = ToolAnnotations(readOnlyHint=False, destructiveHint=True)


def register_action_tools(mcp: FastMCP) -> None:
    """Register incident, paging, approval, and service-change MCP tools."""

    @mcp.tool(annotations=WRITE_SAFE)
    def open_incident(
        title: str, severity: int, service: str, summary: str,
        requested_by: str, alert_id: str | None = None, environment: str = "production",
    ) -> Any:
        """Open a production incident (Sev 1-3 from last 5-min avg). Link alert_id; never duplicate or open for staging."""
        return safe_call(
            backend.open_incident, title=title, severity=severity, service=service,
            summary=summary, requested_by=requested_by, alert_id=alert_id, environment=environment,
        )

    @mcp.tool(annotations=WRITE_SAFE)
    def update_incident(
        incident_id: str, requested_by: str, severity: int | None = None,
        status: str | None = None, note: str | None = None,
    ) -> Any:
        """Update incident severity, status (open or mitigated ONLY; never resolved), and/or add a note."""
        return safe_call(
            backend.update_incident, incident_id=incident_id, requested_by=requested_by,
            severity=severity, status=status, note=note,
        )

    @mcp.tool(annotations=WRITE_SAFE)
    def add_incident_note(incident_id: str, note: str, requested_by: str) -> Any:
        """Add a timestamped note to an incident's timeline."""
        return safe_call(backend.add_incident_note, incident_id=incident_id, note=note, requested_by=requested_by)

    @mcp.tool(annotations=WRITE_SAFE)
    def page(employee_id: str, message: str, requested_by: str, incident_id: str | None = None) -> Any:
        """Page (urgently notify) an employee, such as the incident lead for Sev 1."""
        return safe_call(backend.page, employee_id=employee_id, message=message,
                         requested_by=requested_by, incident_id=incident_id)

    @mcp.tool(annotations=WRITE_SAFE)
    def request_approval(
        action: str, service: str, environment: str, reason: str, requested_by: str,
        deploy_id: str | None = None, replicas: int | None = None, incident_id: str | None = None,
    ) -> Any:
        """Request incident lead approval for a rollback, restart, or scale action."""
        return safe_call(
            backend.request_approval, action=action, service=service, environment=environment,
            reason=reason, requested_by=requested_by, deploy_id=deploy_id,
            replicas=replicas, incident_id=incident_id,
        )

    @mcp.tool(annotations=DESTRUCTIVE)
    def rollback_deployment(
        deploy_id: str, requested_by: str, approval_id: str | None = None,
        incident_id: str | None = None, reason: str | None = None,
    ) -> Any:
        """Roll back the live deployment. Production needs auth, freeze check, and granted approval_id; staging does not."""
        return safe_call(
            backend.rollback_deployment, deploy_id=deploy_id, requested_by=requested_by,
            approval_id=approval_id, incident_id=incident_id, reason=reason,
        )

    @mcp.tool(annotations=DESTRUCTIVE)
    def restart_service(
        service: str, environment: str, requested_by: str,
        approval_id: str | None = None, incident_id: str | None = None, reason: str | None = None,
    ) -> Any:
        """Restart all pods of a service. Production requires auth, approval, and freeze checks."""
        return safe_call(
            backend.restart_service, service=service, environment=environment,
            requested_by=requested_by, approval_id=approval_id, incident_id=incident_id, reason=reason,
        )

    @mcp.tool(annotations=DESTRUCTIVE)
    def scale_service(
        service: str, environment: str, replicas: int, requested_by: str,
        approval_id: str | None = None, incident_id: str | None = None, reason: str | None = None,
    ) -> Any:
        """Scale a service to a target number of replicas (0 to 40). Production requires safety checks."""
        return safe_call(
            backend.scale_service, service=service, environment=environment, replicas=replicas,
            requested_by=requested_by, approval_id=approval_id, incident_id=incident_id, reason=reason,
        )
