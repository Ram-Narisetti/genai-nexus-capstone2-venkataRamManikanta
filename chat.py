"""Interactive CLI chat for testing the Incident Response Agent locally."""
import argparse
import uuid

from agent.core import respond


def parse_args() -> argparse.Namespace:
    """Read optional --user and --session flags from the command line."""
    parser = argparse.ArgumentParser(description="Chat with the Veldra Incident Response Agent.")
    parser.add_argument("--user", default="E1063", help="Employee ID (default: E1063).")
    parser.add_argument("--session", default=None, help="Session ID for conversation memory.")
    return parser.parse_args()


def main() -> None:
    """Run an interactive terminal chat loop."""
    args = parse_args()
    session_id = args.session or f"chat-{uuid.uuid4().hex[:8]}"
    print(f"Veldra Incident Response Agent | user={args.user} | session={session_id}")
    print("Type 'exit' or 'quit' to stop.\n")

    while True:
        try:
            text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting chat.")
            break
        if not text:
            continue
        if text.lower() in ("exit", "quit"):
            print("Goodbye.")
            break
        reply = respond(session_id, args.user, text)
        print(f"\nAgent: {reply}\n")


if __name__ == "__main__":
    main()
