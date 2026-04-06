"""
parser.py — Reads the model's raw string reply and extracts meaning.

This is the "bridge" between what the model writes and what your code can act on.
The format it expects must exactly match what you defined in the system prompt.
"""

import json
import re


def parse_reply(reply: str) -> dict:
    """
    Parse the model's raw string reply into a structured dict.

    Returns one of:
        {"type": "answer",    "content": "the answer text"}
        {"type": "tool_call", "tool_name": "...", "args": {...}}
        {"type": "unknown",   "content": "raw reply"}
    """
    text = reply.strip()

    # ── Case 1: Final answer ──────────────────────────────────────────
    # Model wrote: ANSWER: some text here
    if text.startswith("ANSWER:"):
        content = text[len("ANSWER:"):].strip()
        return {"type": "answer", "content": content}

    # ── Case 2: Tool call ─────────────────────────────────────────────
    # Model wrote:
    #   TOOL: tool_name
    #   ARGS: {"key": "value"}
    if "TOOL:" in text:
        return _parse_tool_call(text)

    # ── Case 3: Unknown format ────────────────────────────────────────
    # Model went off-script. Treat the whole reply as a plain answer.
    # This is a fallback — ideally your system prompt is tight enough
    # that the model always uses TOOL: or ANSWER:.
    return {"type": "unknown", "content": text}


def _parse_tool_call(text: str) -> dict:
    """
    Extract tool name and arguments from a TOOL: / ARGS: block.

    Handles minor formatting variations the model might produce.
    """
    # ── Extract tool name ─────────────────────────────────────────────
    # Find the line starting with TOOL: and grab everything after it
    tool_name = None
    args = {}

    lines = text.splitlines()
    for i, line in enumerate(lines):
        line = line.strip()

        if line.startswith("TOOL:"):
            tool_name = line[len("TOOL:"):].strip()

        elif line.startswith("ARGS:"):
            # Everything after ARGS: on this line
            args_str = line[len("ARGS:"):].strip()

            # Sometimes the model spreads JSON across multiple lines.
            # Collect remaining lines until we have a valid JSON string.
            if not args_str:
                # JSON starts on the next line
                remaining = "\n".join(lines[i+1:]).strip()
                args_str = remaining

            args = _parse_args(args_str)
            break   # done once we hit ARGS

    if tool_name is None:
        # Couldn't extract — return unknown so the loop handles it gracefully
        return {"type": "unknown", "content": text}

    return {
        "type":      "tool_call",
        "tool_name": tool_name,
        "args":      args,
    }


def _parse_args(args_str: str) -> dict:
    """
    Parse the ARGS value into a Python dict.

    Tries JSON first. Falls back to empty dict if parsing fails.
    """
    if not args_str or args_str in ("{}", ""):
        return {}

    # Direct JSON parse
    try:
        result = json.loads(args_str)
        if isinstance(result, dict):
            return result
    except json.JSONDecodeError:
        pass

    # Sometimes the model wraps JSON in backticks — strip them
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", args_str, flags=re.MULTILINE).strip()
    try:
        result = json.loads(cleaned)
        if isinstance(result, dict):
            return result
    except json.JSONDecodeError:
        pass

    # Give up — return empty args and let the tool handle the missing params
    print(f"[parser] Warning: could not parse ARGS: {args_str!r}")
    return {}


# ─────────────────────────────────────────────
# Quick test — run this file directly to verify the parser works
# python parser.py
# ─────────────────────────────────────────────
if __name__ == "__main__":
    test_cases = [
        # Normal tool call
        "TOOL: calculate\nARGS: {\"expression\": \"2 + 2\"}",

        # Final answer
        "ANSWER: The result is 42.",

        # Tool with no args
        "TOOL: get_current_time\nARGS: {}",

        # Write file (multi-arg)
        'TOOL: write_file\nARGS: {"path": "test.txt", "content": "Hello!"}',

        # Off-script model reply
        "I think the answer is probably 42 based on my knowledge.",
    ]

    for case in test_cases:
        result = parse_reply(case)
        print(f"Input:  {case!r}")
        print(f"Parsed: {result}")
        print()
