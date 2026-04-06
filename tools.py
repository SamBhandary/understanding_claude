"""
tools.py — All the tools the agent can use.

Each tool is just a plain Python function.
TOOLS dict maps string names → actual functions.
TOOL_DESCRIPTIONS is injected into the system prompt so the model knows what's available.
"""

import os
import math
import datetime


# ─────────────────────────────────────────────
# Tool: Calculator
# ─────────────────────────────────────────────
def calculate(expression: str) -> str:
    """
    Safely evaluate a math expression.
    Supports: +, -, *, /, **, sqrt(), floor(), ceil(), round(), pi, e
    """
    # Safe namespace — only math functions, no builtins
    safe_globals = {
        "__builtins__": {},
        "sqrt":  math.sqrt,
        "floor": math.floor,
        "ceil":  math.ceil,
        "round": round,
        "abs":   abs,
        "pi":    math.pi,
        "e":     math.e,
        "log":   math.log,
        "sin":   math.sin,
        "cos":   math.cos,
        "tan":   math.tan,
    }
    try:
        result = eval(expression, safe_globals)
        return str(result)
    except Exception as ex:
        return f"Error evaluating '{expression}': {ex}"


# ─────────────────────────────────────────────
# Tool: List directory
# ─────────────────────────────────────────────
def list_directory(path: str = ".") -> str:
    """List files and folders at the given path."""
    try:
        entries = os.listdir(path)
        if not entries:
            return f"Directory '{path}' is empty."
        lines = []
        for entry in sorted(entries):
            full = os.path.join(path, entry)
            kind = "DIR " if os.path.isdir(full) else "FILE"
            lines.append(f"  [{kind}] {entry}")
        return f"Contents of '{path}':\n" + "\n".join(lines)
    except FileNotFoundError:
        return f"Error: path '{path}' not found."
    except Exception as ex:
        return f"Error listing directory: {ex}"


# ─────────────────────────────────────────────
# Tool: Read file
# ─────────────────────────────────────────────
def read_file(path: str) -> str:
    """Read the contents of a text file."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        if not content.strip():
            return f"File '{path}' is empty."
        return f"Contents of '{path}':\n{content}"
    except FileNotFoundError:
        return f"Error: file '{path}' not found."
    except Exception as ex:
        return f"Error reading file: {ex}"


# ─────────────────────────────────────────────
# Tool: Write file
# ─────────────────────────────────────────────
def write_file(path: str, content: str) -> str:
    """Write text content to a file. Creates the file if it doesn't exist."""
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Successfully wrote {len(content)} characters to '{path}'."
    except Exception as ex:
        return f"Error writing file: {ex}"


# ─────────────────────────────────────────────
# Tool: Get current time
# ─────────────────────────────────────────────
def get_current_time(timezone: str = "UTC") -> str:
    """Return the current date and time."""
    now = datetime.datetime.utcnow()
    return f"Current time (UTC): {now.strftime('%Y-%m-%d %H:%M:%S')}"


# ─────────────────────────────────────────────
# Tool: Word count
# ─────────────────────────────────────────────
def word_count(text: str) -> str:
    """Count words, characters, and lines in a piece of text."""
    words = len(text.split())
    chars = len(text)
    lines = len(text.splitlines())
    return f"Words: {words}, Characters: {chars}, Lines: {lines}"


# ─────────────────────────────────────────────
# TOOLS registry — string name → function
# This is what the dispatcher looks up at runtime.
# ─────────────────────────────────────────────
TOOLS: dict = {
    "calculate":       calculate,
    "list_directory":  list_directory,
    "read_file":       read_file,
    "write_file":      write_file,
    "get_current_time": get_current_time,
    "word_count":      word_count,
}


# ─────────────────────────────────────────────
# TOOL_DESCRIPTIONS — injected into the system prompt
# The model reads this to know what tools exist and what args they take.
# Format must match what parse_reply() expects.
# ─────────────────────────────────────────────
TOOL_DESCRIPTIONS = """
calculate(expression: str)
  → Evaluate a math expression. Supports +, -, *, /, **, sqrt(), pi, e, log(), sin(), cos()
  → Example: TOOL: calculate
             ARGS: {"expression": "sqrt(144) + 10 * 2"}

list_directory(path: str = ".")
  → List files and folders at a path. Defaults to current directory.
  → Example: TOOL: list_directory
             ARGS: {"path": "."}

read_file(path: str)
  → Read contents of a text file.
  → Example: TOOL: read_file
             ARGS: {"path": "notes.txt"}

write_file(path: str, content: str)
  → Write text to a file. Creates if it doesn't exist, overwrites if it does.
  → Example: TOOL: write_file
             ARGS: {"path": "notes.txt", "content": "Hello world"}

get_current_time(timezone: str = "UTC")
  → Get the current date and time.
  → Example: TOOL: get_current_time
             ARGS: {}

word_count(text: str)
  → Count words, characters, and lines in a string.
  → Example: TOOL: word_count
             ARGS: {"text": "The quick brown fox"}
""".strip()
