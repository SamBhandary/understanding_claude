"""
chat.py — Interactive terminal chat with your agent.

Run this to talk to your agent directly:
    python chat.py

Type 'quit' or 'exit' to stop.
Type 'tools' to list available tools.
"""

from agent import run_agent
from tools import TOOLS, TOOL_DESCRIPTIONS


def main():
    print("╔══════════════════════════════════════════════════╗")
    print("║           Simple Python Agent — Chat             ║")
    print("║  Type 'tools' to list tools. 'quit' to exit.    ║")
    print("╚══════════════════════════════════════════════════╝\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break

        if user_input.lower() == "tools":
            print("\nAvailable tools:")
            print("─" * 40)
            for name in TOOLS:
                print(f"  • {name}")
            print()
            continue

        # Run the agent — verbose=True shows each step
        answer = run_agent(user_input, verbose=True)


if __name__ == "__main__":
    main()
