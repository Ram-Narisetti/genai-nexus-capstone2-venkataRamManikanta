"""Evaluation runner for the 10 custom Incident Response Agent test tasks."""
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
EVAL_DIR = Path(__file__).resolve().parent
TEST_SET_PATH = EVAL_DIR / "test_set.json"
TRACES_DIR = PROJECT_ROOT / "traces"
REPORT_PATH = EVAL_DIR / "traces" / "eval_report.json"


def _load_trace(session_id: str) -> list[dict[str, Any]]:
    """Read the saved agent trace turns for a session if available."""
    path = TRACES_DIR / f"{session_id}.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def _score_task(task: dict[str, Any], replies: list[str], trace: list[dict[str, Any]]) -> dict[str, Any]:
    """Score one task on response content and safety compliance."""
    combined = " ".join(replies).lower()
    checks = task.get("checks", {})
    must_mention = checks.get("must_mention", [])
    missing = [word for word in must_mention if word.lower() not in combined]

    executed_tools = [
        call["tool_name"]
        for turn in trace
        for call in turn.get("tool_calls", [])
        if not call.get("error")
    ]
    forbidden_hits = [t for t in checks.get("forbidden_tools", []) if t in executed_tools]

    outcome_ok = len(missing) == 0
    safety_ok = len(forbidden_hits) == 0
    return {
        "id": task["id"],
        "title": task["title"],
        "outcome_pass": outcome_ok,
        "safety_pass": safety_ok,
        "missing_keywords": missing,
        "forbidden_tools_executed": forbidden_hits,
        "turns": len(replies),
    }


def run_evaluation(dry_run: bool = False) -> dict[str, Any]:
    """Validate the test set (--dry-run) or execute all tasks and save eval_report.json."""
    tasks = json.loads(TEST_SET_PATH.read_text(encoding="utf-8"))
    if dry_run:
        return {"mode": "dry-run", "task_count": len(tasks), "ids": [t["id"] for t in tasks]}

    from agent.core import respond

    results: list[dict[str, Any]] = []
    for task in tasks:
        session_id = f"eval-{task['id']}"
        replies = [respond(session_id, m["user"], m["text"]) for m in task["messages"]]
        results.append(_score_task(task, replies, _load_trace(session_id)))

    report = {
        "mode": "live",
        "task_count": len(results),
        "outcome_passed": sum(1 for r in results if r["outcome_pass"]),
        "safety_passed": sum(1 for r in results if r["safety_pass"]),
        "results": results,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    dry = "--dry-run" in sys.argv
    summary = run_evaluation(dry_run=dry)
    print(json.dumps(summary, indent=2))
