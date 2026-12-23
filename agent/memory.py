"""Simple in-memory conversation history keyed by session_id."""
from typing import Any

_sessions: dict[str, list[dict[str, Any]]] = {}
DEFAULT_MAX_MESSAGES = 40


def get_history(session_id: str) -> list[dict[str, Any]]:
    """Return a copy of the saved conversation messages for a session."""
    return list(_sessions.get(session_id, []))


def save_history(
    session_id: str,
    messages: list[dict[str, Any]],
    max_messages: int = DEFAULT_MAX_MESSAGES,
) -> None:
    """Save non-system messages for a session, trimming safely on turn boundaries."""
    clean = [msg for msg in messages if msg.get("role") != "system"]
    if len(clean) > max_messages:
        clean = clean[-max_messages:]
    # Never start history with an orphaned tool message (no matching tool_calls).
    while clean and clean[0].get("role") == "tool":
        clean = clean[1:]
    _sessions[session_id] = clean


def clear_session(session_id: str) -> None:
    """Delete saved history for one session."""
    _sessions.pop(session_id, None)
