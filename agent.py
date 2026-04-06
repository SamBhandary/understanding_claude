"""
agent.py — The core agent loop.

This is the "orchestrator" you wrote yourself.
The LLM (Claude via Anthropic API) is the magic black box.
Everything else — tools, parsing, looping — is plain Python.
"""

import json
import anthropic

from tools import TOOLS, TOOL_DESCRIPTIONS
from parser import parse_reply


# ─────────────────────────────────────────────
# The magic black box
# Takes a list of messages, returns a string reply.
# ─────────────────────────────────────────────
client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from environment

def magic_box(messages: list[dict]) -> str:
    """Call Claude. Takes conversation history, returns next reply as a string."""
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",   # fast + cheap, good for agents
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=messages,  
    )
    return response.content[0].text


# ─────────────────────────────────────────────
# System prompt — the contract with the model
# You define the tool format here. Your parser must match it.
# ─────────────────────────────────────────────
SYSTEM_PROMPT = f"""
You are a helpful agent. You can use tools to answer questions.

AVAILABLE TOOLS:
{TOOL_DESCRIPTIONS}

HOW TO USE A TOOL:
When you need to call a tool, reply with EXACTLY this format (nothing else):

TOOL: tool_name
ARGS: {{"arg1": "value1", "arg2": "value2"}}

HOW TO GIVE A FINAL ANSWER:
When you have enough information to answer the user, reply with EXACTLY:

ANSWER: your answer here

RULES:
- Only call one tool at a time.
- After receiving a tool result, decide: do you need another tool, or can you answer?
- Never make up tool results. Always call the tool if you need data.
- Keep answers concise and direct.
""".strip()


# ─────────────────────────────────────────────
# The agent loop — the orchestrator you wrote
# ─────────────────────────────────────────────
def run_agent(user_task: str, verbose: bool = True) -> str:
    """
    Run the agent loop for a given task.
    Returns the final answer string.
    """
    messages = [
        {"role": "user", "content": user_task}
    ]

    if verbose:
        print(f"\n{'='*60}")
        print(f"TASK: {user_task}")
        print(f"{'='*60}")

    step = 0
    while True:
        step += 1
        if verbose:
            print(f"\n[Step {step}] Calling the model...")

        # 1. Call the black box
        reply = magic_box(messages)

        if verbose:
            print(f"messages sent to model: {json.dumps(messages, indent=2)}")
            print(f"[Model replied]:\n{reply}")

        # 2. Append model reply to history
        messages.append({"role": "assistant", "content": reply})

        # 3. Parse the reply
        parsed = parse_reply(reply)

        # 4. Is it a final answer?
        if parsed["type"] == "answer":
            if verbose:
                print(f"\n{'='*60}")
                print(f"FINAL ANSWER: {parsed['content']}")
                print(f"{'='*60}\n")
            return parsed["content"]

        # 5. Is it a tool call?
        elif parsed["type"] == "tool_call":
            tool_name = parsed["tool_name"]
            args = parsed["args"]

            if verbose:
                print(f"\n[Executing tool]: {tool_name}({args})")

            # 6. Look up and call the actual function
            if tool_name not in TOOLS:
                result = f"Error: unknown tool '{tool_name}'. Available: {list(TOOLS.keys())}"
            else:
                try:
                    result = TOOLS[tool_name](**args)
                except Exception as e:
                    result = f"Error running {tool_name}: {e}"

            if verbose:
                print(f"[Tool result]: {result}")

            # 7. Inject result back into history as a user message
            messages.append({
                "role": "user",
                "content": f"Tool result for {tool_name}:\n{result}"
            })

        # 8. Model gave neither — something went wrong
        else:
            if verbose:
                print(f"[Warning] Unexpected reply format. Treating as final answer.")
            return reply

        # Safety valve — stop after 10 steps to avoid infinite loops
        if step >= 10:
            return "Agent hit step limit (10). Last reply: " + reply


# ─────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────
if __name__ == "__main__":
    # Try a few tasks that use different tools
    tasks = [
        "What is 1337 * 42, and then what is that result divided by 7?",
        "What files are in the current directory?",
        "Save a note saying 'Hello from the agent!' to a file called my_note.txt, then read it back.",
    ]

    for task in tasks:
        run_agent(task, verbose=True)
        print("\n")
