"""Batch runner matching the capstone format: python run_tasks.py <tasks> <results>."""
import json
import sys
from pathlib import Path

from agent.core import respond
from agent.memory import clear_session


def run_tasks(tasks_path: Path, results_path: Path) -> None:
    """Run each task in a fresh session and write replies in order to results_path."""
    tasks = json.loads(tasks_path.read_text(encoding="utf-8"))
    results = []
    for task in tasks:
        session_id = str(task["id"])
        clear_session(session_id)
        replies = [
            respond(session_id, msg["user"], msg["text"])
            for msg in task["messages"]
        ]
        results.append({"id": session_id, "replies": replies})

    results_path.parent.mkdir(parents=True, exist_ok=True)
    results_path.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def main(argv: list[str]) -> int:
    """Parse CLI paths and execute batch tasks."""
    if len(argv) != 3:
        print("Usage: python run_tasks.py <tasks.json> <results.json>")
        return 2
    run_tasks(Path(argv[1]), Path(argv[2]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
