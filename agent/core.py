"""Core Incident Response Agent loop using MCP over STDIO and Gemini."""
import asyncio
import json
import time
from typing import Any

from agent.client import (
    build_system_prompt, create_llm_client, get_model_name,
    load_policy_docs, mcp_tools_to_openai, open_mcp_session,
)
from agent.memory import get_history, save_history
from agent.safety import check_tool_call
from agent.trace import DEFAULT_LOG_CHAR_LIMIT, DEFAULT_RESULT_CHAR_LIMIT, save_trace, truncate_text

MAX_STEPS = 12


def _extract_tool_text(result: Any) -> str:
    """Extract plain text from an MCP CallToolResult."""
    return "\n".join(getattr(i, "text", str(i)) for i in result.content) if getattr(result, "content", None) else "{}"

def _unwrap_error(exc: BaseException) -> str:
    """Extract the real root error from nested asyncio/anyio ExceptionGroups."""
    while isinstance(exc, BaseExceptionGroup) and exc.exceptions:
        exc = exc.exceptions[0]
    return f"{type(exc).__name__}: {exc}"

def _parse_args(raw_args: str | None) -> dict[str, Any]:
    """Safely parse JSON tool arguments returned by the model."""
    try:
        parsed = json.loads(raw_args) if raw_args else {}
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


async def _execute_tool(session: Any, name: str, args: dict[str, Any], user: str) -> tuple[str, dict[str, Any]]:
    """Run safety checks, call the MCP tool, truncate large outputs, and return trace metadata."""
    start = time.perf_counter()
    error: str | None = None
    blocked = await check_tool_call(session, name, args, user)
    if blocked:
        output, error = json.dumps({"error": blocked}), blocked
    else:
        try:
            output = _extract_tool_text(await session.call_tool(name, args))
        except Exception as exc:
            error = f"Tool {name} failed: {exc}"
            output = json.dumps({"error": error})
    limit = DEFAULT_LOG_CHAR_LIMIT if name == "search_logs" else DEFAULT_RESULT_CHAR_LIMIT
    output = truncate_text(output, limit)
    event = {
        "tool_name": name, "arguments": args, "result": output,
        "duration_ms": round((time.perf_counter() - start) * 1000, 1), "error": error,
    }
    return output, event


async def _run_turn(session_id: str, user: str, message: str) -> str:
    """Run one user turn through the MCP-backed tool-calling agent loop."""
    turn_start = time.perf_counter()
    tool_events: list[dict[str, Any]] = []
    errors: list[str] = []
    reply = f"Stopped after reaching the maximum limit of {MAX_STEPS} tool-call steps."
    try:
        llm, model = create_llm_client(), get_model_name()
        async with open_mcp_session() as session:
            openai_tools = mcp_tools_to_openai((await session.list_tools()).tools)
            policy_docs = await load_policy_docs(session)
            messages: list[dict[str, Any]] = [
                {"role": "system", "content": build_system_prompt(user, policy_docs)},
                *get_history(session_id),
                {"role": "user", "content": f"[Employee {user}] {message}"},
            ]
            for _ in range(MAX_STEPS):
                resp = llm.chat.completions.create(model=model, messages=messages, tools=openai_tools, temperature=0.0)
                msg = resp.choices[0].message
                messages.append(msg.model_dump(exclude_none=True))
                if not msg.tool_calls:
                    save_history(session_id, messages)
                    reply = msg.content or "No response generated."
                    break
                for call in msg.tool_calls:
                    output, event = await _execute_tool(session, call.function.name, _parse_args(call.function.arguments), user)
                    tool_events.append(event)
                    if event["error"]:
                        errors.append(event["error"])
                    messages.append({"role": "tool", "tool_call_id": call.id, "content": output})
    except Exception as exc:
        msg = _unwrap_error(exc)
        errors.append(msg)
        reply = f"Agent error: {msg}"
    finally:
        save_trace(session_id, user, message, reply, tool_events, (time.perf_counter() - turn_start) * 1000, errors)
    return reply


def respond(session_id: str, user: str, message: str) -> str:
    """Public entry point for handling one conversation message."""
    return asyncio.run(_run_turn(session_id, user, message))
