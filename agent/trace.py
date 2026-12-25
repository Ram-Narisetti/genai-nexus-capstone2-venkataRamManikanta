"""JSON trace writer and tool-output length limits for the Incident Response Agent."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

TRACES_DIR = Path(__file__).resolve().parents[1] / "traces"
DEFAULT_LOG_CHAR_LIMIT = 4000
DEFAULT_RESULT_CHAR_LIMIT = 8000


def truncate_text(text: str, max_chars: int = DEFAULT_RESULT_CHAR_LIMIT) -> str:
    """Limit tool output text sent to Gemini so logs cannot overflow the context."""
    if len(text) <= max_chars:
        return text
    omitted = len(text) - max_chars
    return f"{text[:max_chars]}\n... [truncated {omitted} chars]"


def _safe_filename(session_id: str) -> str:
    """Convert a session_id into a safe filename stem."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", session_id.strip())
    return cleaned or "session"


def save_trace(
    session_id: str,
    employee_id: str,
    user_message: str,
    assistant_response: str,
    tool_calls: list[dict[str, Any]],
    duration_ms: float,
    errors: list[str] | None = None,
) -> Path:
    """Append one conversation turn trace to traces/<session_id>.json."""
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    path = TRACES_DIR / f"{_safe_filename(session_id)}.json"

    existing: list[dict[str, Any]] = []
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                existing = loaded
        except (json.JSONDecodeError, OSError):
            existing = []

    record = {
        "session_id": session_id,
        "employee_id": employee_id,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "user_message": user_message,
        "assistant_response": assistant_response,
        "duration_ms": round(duration_ms, 1),
        "tool_calls": tool_calls,
        "errors": errors or [],
    }
    existing.append(record)
    path.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
    return path
