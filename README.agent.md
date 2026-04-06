# How this agent actually works

A ground-up explanation of every moving part — no frameworks, no magic.

---

## The one rule to remember

**The model is stateless and passive. It never "runs". You run it.**

Every time you call `magic_box()`, the model reads the entire conversation
from scratch, writes one reply, and stops. It has no memory between calls.
Your `while` loop is what makes it feel like a thinking, acting agent.

---

## The three files and what each one owns

```
agent.py   — the loop         (calls the model, dispatches tools, loops)
tools.py   — the actions      (actual Python functions the agent can execute)
parser.py  — the translator   (converts model's raw text into structured data)
```

They are deliberately separate. If you want to add a tool, you only touch
`tools.py`. If the model changes its output format, you only touch `parser.py`.
The loop in `agent.py` never needs to know what tools exist.

---

## Step-by-step: what happens when you type a task

### 1. You call `run_agent("What is 12 * 99?")`

`agent.py` builds the initial messages list:

```python
messages = [
    {"role": "user", "content": "What is 12 * 99?"}
]
```

That's it. Just a list of dicts. This list will grow with every turn.

---

### 2. The system prompt is sent alongside every call

Before calling the model, `agent.py` attaches `SYSTEM_PROMPT` — a string
you wrote that tells the model:

- what tools exist (copy-pasted from `TOOL_DESCRIPTIONS` in `tools.py`)
- the exact text format to use when it wants a tool
- the exact text format to use when it has a final answer

```
TOOL: tool_name
ARGS: {"arg": "value"}
```

```
ANSWER: the answer here
```

The model doesn't invent this format. You invented it. You told the model
to use it. Your parser then reads it. Both sides of the contract are yours.

---

### 3. `magic_box(messages)` is called — the model replies

Claude receives the system prompt + messages list, and writes one string back.
Because it read your system prompt, it replies in your format:

```
TOOL: calculate
ARGS: {"expression": "12 * 99"}
```

This is just text. A plain Python string. Nothing has been "called" yet.

---

### 4. `parse_reply()` translates the string into a dict

`parser.py` reads the string line by line:

- sees `TOOL:` → extracts `"calculate"`
- sees `ARGS:` → runs `json.loads()` → gets `{"expression": "12 * 99"}`
- returns `{"type": "tool_call", "tool_name": "calculate", "args": {...}}`

This is the answer to "how does the agent understand the model's message":
it's string splitting and `json.loads()`. That's all.

---

### 5. The dispatcher looks up and calls the function

```python
fn = TOOLS["calculate"]        # dict lookup → the calculate function object
result = fn(**{"expression": "12 * 99"})  # same as calculate(expression="12 * 99")
# result = "1188"
```

`TOOLS` in `tools.py` is just:

```python
TOOLS = {
    "calculate": calculate,   # the actual function
    "read_file": read_file,
    ...
}
```

`TOOLS["calculate"]` returns the function itself (not its result).
`**args` unpacks the dict as keyword arguments.
The function runs. You get a result string back.

---

### 6. The result is injected into the message history

```python
messages.append({
    "role": "user",
    "content": "Tool result for calculate:\n1188"
})
```

Note: it goes in as a `"user"` message. That's because the Anthropic API
alternates user/assistant turns. The model will read this as "the environment
told me the result was 1188."

---

### 7. The loop calls the model again

Now `messages` looks like this:

```python
[
    {"role": "user",      "content": "What is 12 * 99?"},
    {"role": "assistant", "content": "TOOL: calculate\nARGS: {\"expression\": \"12 * 99\"}"},
    {"role": "user",      "content": "Tool result for calculate:\n1188"},
]
```

The model reads this full transcript, sees it already called the tool and
got the result, and now writes:

```
ANSWER: 12 × 99 = 1,188
```

---

### 8. `parse_reply()` sees `ANSWER:` — the loop exits

```python
if parsed["type"] == "answer":
    return parsed["content"]   # "12 × 99 = 1,188"
```

Done. Two model calls, one tool execution, one final answer.

---

## What "multi-step" looks like

If the task needs two tools (e.g. "calculate X then write the result to a file"),
the loop just runs more iterations:

```
Turn 1: model → TOOL: calculate     → you run it → append result
Turn 2: model → TOOL: write_file    → you run it → append result
Turn 3: model → ANSWER: done        → loop exits
```

The model doesn't "plan ahead" in some persistent way. On each turn it reads
the full transcript and decides what the next single action should be.
The illusion of multi-step planning comes from the growing message history
you maintain and re-send every time.

---

## Why the model follows your format

Because you told it to in the system prompt, and LLMs are very good at
following formatting instructions. If the model goes off-script and writes
something that doesn't start with `TOOL:` or `ANSWER:`, `parse_reply()`
returns `{"type": "unknown"}` and the loop treats the whole reply as a
final answer. That's the fallback.

In production agents you'd retry, or ask the model to try again. Here,
the fallback is intentionally simple.

---

## How to add a new tool (3 steps, one file)

Open `tools.py` and:

**1. Write the function**

```python
def shout(text: str) -> str:
    """Converts text to uppercase."""
    return text.upper() + "!!!"
```

**2. Add it to TOOLS**

```python
TOOLS = {
    ...
    "shout": shout,
}
```

**3. Add it to TOOL_DESCRIPTIONS**

```
shout(text: str)
  → Converts text to uppercase with exclamation marks.
  → Example: TOOL: shout
             ARGS: {"text": "hello world"}
```

Nothing else changes. The agent loop and parser are completely unaware of
which tools exist — they just dispatch to whatever name the model outputs,
and `TOOLS[name]` either finds the function or raises a `KeyError` (which
the loop catches and sends back as an error message to the model).

---

## The whole loop in 15 lines

Strip away all the comments and error handling, and the entire agent is:

```python
messages = [{"role": "user", "content": task}]

while True:
    reply = magic_box(messages)
    messages.append({"role": "assistant", "content": reply})

    parsed = parse_reply(reply)

    if parsed["type"] == "answer":
        return parsed["content"]

    if parsed["type"] == "tool_call":
        result = TOOLS[parsed["tool_name"]](**parsed["args"])
        messages.append({"role": "user", "content": f"Tool result: {result}"})
```

Everything else in the project is just making this robust, readable,
and easy to extend.