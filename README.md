# Simple Python Agent

A minimal, fully readable agent built from scratch.
No LangChain. No magic. Just Python + the Anthropic API.

## Project structure

```
agent_project/
├── agent.py        ← The agent loop (orchestrator)
├── tools.py        ← All tool functions + registry
├── parser.py       ← Parses the model's raw text output
├── chat.py         ← Interactive terminal chat
└── requirements.txt
```

## How it works (in one paragraph)

You call `magic_box(messages)` — that's Claude. It returns a plain string.
Your `while` loop in `agent.py` reads that string, calls `parse_reply()` to
figure out if it's a tool call or a final answer, executes the tool if needed,
appends the result to the message history, and loops. That's the entire agent.

## Setup

```bash
# 1. Install dependency
pip install anthropic

# 2. Set your API key
export ANTHROPIC_API_KEY="sk-ant-..."

# 3. Run the interactive chat
python chat.py

# Or run the demo tasks
python agent.py
```

## Example session

```
You: What is 1337 * 42?

[Step 1] Calling the model...
[Model replied]:
TOOL: calculate
ARGS: {"expression": "1337 * 42"}

[Executing tool]: calculate({'expression': '1337 * 42'})
[Tool result]: 56154

[Step 2] Calling the model...
[Model replied]:
ANSWER: 1337 × 42 = 56,154

FINAL ANSWER: 1337 × 42 = 56,154
```

## Adding a new tool

1. Write a normal Python function in `tools.py`
2. Add it to the `TOOLS` dict
3. Add a description to `TOOL_DESCRIPTIONS`

That's it. The agent will automatically be able to use it.

```python
def shout(text: str) -> str:
    return text.upper() + "!!!"

TOOLS["shout"] = shout

# Add to TOOL_DESCRIPTIONS:
# shout(text: str)
#   → Converts text to uppercase with exclamation marks.
#   → Example: TOOL: shout
#              ARGS: {"text": "hello world"}
```

## Files explained

### agent.py
The orchestrator. Contains:
- `magic_box()` — calls Claude via the Anthropic API
- `SYSTEM_PROMPT` — tells the model about available tools and the format to use
- `run_agent()` — the while loop that drives everything

### tools.py
All the things the agent can actually *do*. Each tool is a plain function.
`TOOLS` is a dict mapping string names to functions — used by the dispatcher.
`TOOL_DESCRIPTIONS` is a string injected into the system prompt.

### parser.py
Reads the model's raw string output and returns a structured dict.
Handles: `ANSWER:` replies, `TOOL: / ARGS:` calls, and unknown formats.

### chat.py
A simple REPL so you can type tasks interactively in the terminal.
