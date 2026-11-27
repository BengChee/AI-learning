# 02 — The Harness Is Stateful, the Model Is Stateless

Date: 2026-11-06

---

## The idea

| | **Model** (e.g. Claude, GPT) | **Harness** (e.g. Copilot CLI, Copilot Chat in VS Code, Claude Code) |
|---|---|---|
| What it is | A function: text in → text out | The program wrapped around the model |
| Memory | **None.** Each API call starts from nothing | **Keeps all state**: chat history, tool results, files, settings |
| Job | Predict the next tokens from the input it's given | Build the input, send it, run the tools the model asks for, save the results |

**Stateless** means the model remembers nothing between calls. If you leave something out of the request, the model never sees it.

**Stateful** means the harness stores information across turns and sends what's needed again with every request.

---

## How a "conversation" really works

```mermaid
sequenceDiagram
    participant U as You
    participant H as Harness (stateful)
    participant M as Model (stateless)
    U->>H: "Fix the bug"
    H->>M: system prompt + tools + [msg1]
    M-->>H: "call read_file(x)"
    H->>H: runs tool, saves result
    H->>M: system prompt + tools + [msg1, tool call, tool result]
    M-->>H: "Here's the fix"
    U->>H: "Now add a test"
    H->>M: system prompt + tools + [ENTIRE history so far + msg2]
```

- Every request sends the **whole conversation again**, so requests get larger with each turn.
- A tool call is a round trip:
  1. The model *asks* for a tool.
  2. The **harness** runs it.
  3. The harness sends the result back in the next request.

---

## What the harness keeps track of
- Conversation history (your messages, the model's replies, tool calls and results)
- The system prompt and tool definitions, sent with every request
- Files on disk and the terminal
- Memory and instruction files, e.g. `.github/copilot-instructions.md` and `/memories/`. These are loaded and inserted into the prompt so it *seems* like the model remembers.
- Session logs, e.g. `~/.copilot/session-state/` for Copilot CLI

---

## Why it matters
1. **The request logger proves it.** Each captured request includes the full message history so far. See [01-running-and-logging.md](01-running-and-logging.md).
2. **Context window limits.** History keeps growing, so eventually the harness has to trim or summarize it ("compaction"). Anything dropped is gone as far as the model can tell.
3. **New chat = blank slate.** The model only "knows" your project through what the harness loads, such as instruction files and memory.
4. **Changing models mid-conversation works** because the history belongs to the harness, not the model.
5. **Cost and speed.** Re-sending the history means more input tokens on every turn. Long chats get slower and cost more.

---

## Caveats
- **Prompt caching** (provider side) avoids reprocessing a repeated prompt prefix. It saves time and money but is **not** memory. The full prompt is still logically sent each time.
- Some APIs store conversation state on the server, e.g. OpenAI Responses `previous_response_id`. That state lives in the **API service**, not the model, and it's inserted into the input just the same.
- Model **weights** never change during your chat. The model doesn't learn from your conversation.

---

## Key takeaway
> The model is like a brilliant expert with no memory: every time, you hand them the complete file and they answer from it. The harness is the assistant who keeps that file up to date.
