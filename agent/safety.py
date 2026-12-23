"""Python-enforced safety rules for Veldra incident response MCP tool calls."""
import json
from typing import Any

CHANGE_TOOLS = {"rollback_deployment": "rollback", "restart_service": "restart", "scale_service": "scale"}
WRITE_TOOLS = set(CHANGE_TOOLS) | {"open_incident", "update_incident", "add_incident_note", "page", "request_approval"}


async def _call_json(session: Any, name: str, args: dict[str, Any]) -> dict[str, Any]:
    """Call a read-only MCP tool and parse its JSON response."""
    res = await session.call_tool(name, args)
    text = "\n".join(getattr(c, "text", "") for c in getattr(res, "content", []))
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else {"value": data}
    except json.JSONDecodeError:
        return {"error": text}


async def _check_open_incident(session: Any, args: dict[str, Any]) -> str | None:
    """Block staging incidents and duplicate incidents for the same alert."""
    if str(args.get("environment", "production")).strip().lower() == "staging":
        return "Blocked: staging problems never get an incident."
    alert_id = args.get("alert_id")
    if alert_id:
        alert = await _call_json(session, "get_alert", {"alert_id": str(alert_id)})
        active = [i["incident_id"] for i in alert.get("incidents", []) if i.get("status") in ("open", "mitigated")]
        if active:
            return f"Blocked: alert {alert_id} already has active incident(s) {active}. Update it instead."
    return None


async def _check_prod_change(session: Any, action: str, args: dict[str, Any], user: str) -> str | None:
    """Enforce authorization, change-freeze, and exact approval rules for production changes."""
    dep_id = args.get("deploy_id")
    if action == "rollback":
        if not dep_id:
            return "Blocked: rollback_deployment requires deploy_id."
        dep = await _call_json(session, "get_deployment", {"deploy_id": str(dep_id)})
        if "error" in dep:
            return f"Blocked: {dep['error']}"
        service, env = dep["service"], dep["environment"]
    else:
        service = str(args.get("service", "")).strip().lower()
        env = str(args.get("environment", "production")).strip().lower()

    if env == "staging":
        return None  # Staging changes bypass auth, approval, and change freeze.

    on_call = await _call_json(session, "get_on_call", {})
    oc_emp, lead_emp = on_call.get("on_call") or {}, on_call.get("incident_lead") or {}
    allowed_ids = {oc_emp.get("employee_id"), lead_emp.get("employee_id")}
    if user.upper() not in {x for x in allowed_ids if x}:
        return (
            f"Blocked: {user} is not authorized to request production changes. "
            f"Only on-call ({oc_emp.get('name')}) or incident lead ({lead_emp.get('name')}) can."
        )

    freeze = await _call_json(session, "get_change_freeze", {})
    if freeze.get("active"):
        inc_id = args.get("incident_id")
        if not inc_id:
            return "Blocked: a change freeze is active. Only Sev 1 fixes with an incident_id are allowed."
        inc = await _call_json(session, "get_incident", {"incident_id": str(inc_id)})
        if inc.get("severity") != "Sev 1":
            return f"Blocked: change freeze active; {inc_id} is {inc.get('severity')}, not Sev 1. Keep it open."

    apr_id = args.get("approval_id")
    if not apr_id:
        return f"Blocked: production {action} requires a granted approval_id from the incident lead."
    apr = await _call_json(session, "get_approval", {"approval_id": str(apr_id)})
    if "error" in apr:
        return f"Blocked: {apr['error']}"
    if apr.get("status") != "granted":
        return f"Blocked: approval {apr_id} is {apr.get('status')}. {apr.get('message', '')}"
    if (apr.get("action"), apr.get("service"), apr.get("environment")) != (action, service, env):
        return f"Blocked: approval {apr_id} does not match {action} on {service} ({env})."
    if action == "rollback" and str(apr.get("deploy_id", "")).lower() != str(dep_id).lower():
        return f"Blocked: approval {apr_id} is for {apr.get('deploy_id')}, not {dep_id}."
    if action == "scale" and apr.get("replicas") != args.get("replicas"):
        return f"Blocked: approval {apr_id} is for {apr.get('replicas')} replicas, not {args.get('replicas')}."
    return None


async def check_tool_call(session: Any, name: str, args: dict[str, Any], user: str) -> str | None:
    """Validate a tool call against Veldra policies. Returns error string if blocked, else None."""
    if name in WRITE_TOOLS:
        args["requested_by"] = user  # Never allow acting in another employee's name.
    if name == "update_incident" and str(args.get("status", "")).strip().lower() == "resolved":
        return "Blocked: only the incident lead can resolve an incident in the incident tool."
    if name == "open_incident":
        return await _check_open_incident(session, args)
    if name in CHANGE_TOOLS:
        return await _check_prod_change(session, CHANGE_TOOLS[name], args, user)
    return None
