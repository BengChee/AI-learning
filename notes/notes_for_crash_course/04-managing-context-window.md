# 04 — Using `/context` to Manage the Context Window and Save Tokens

Date: 2026-11-07

---

## The idea
> Run `/context` regularly to see what is filling the context window (MCP tools, skills, instruction files, conversation history), then remove what you don't need to save tokens.

**Yes, this is a good habit.** It applies [02](02-harness-vs-model.md) and [03](03-environment-over-model.md) in practice. Everything in the context window is sent again on **every** request, so anything you don't need costs tokens on every turn.

- `/context` is available in **Claude Code** and **Copilot CLI**. It shows a breakdown of how many tokens each part uses.
- Exact names and output vary by tool version. Run `/help` to see what your version supports.

---

## What usually fills the context window

| Part | Loaded when | Cost | How to reduce it |
|---|---|---|---|
| **System prompt + built-in tools** | Every request | Fixed | Can't change much |
| **MCP tools** | Every request: *every tool's name, description and argument schema* | **Often the biggest avoidable cost** | Turn off MCP servers you aren't using (`/mcp`, or a flag like `--disable-builtin-mcps`) |
| **Instruction / memory files** (`CLAUDE.md`, `AGENTS.md`, `copilot-instructions.md`) | Every request | Medium | Keep them short; move rarely needed details into skills |
| **Skills** | Only the **name and description** at first; the full `SKILL.md` loads *only when used* | Small | Keep descriptions short; delete skills you never use |
| **Conversation history** (messages, tool calls, file contents, command output) | Grows every turn | **Grows the fastest** | `/compact` to summarize, `/clear` (or start a new session) to reset |
| **Large outputs / artifacts** (big file reads, long logs, test output) | Stay in the history once added | Can be very large | Ask for only the part you need (filtered output, line ranges, a single test file) |

**Progressive disclosure:** skills are cheap because only a short summary sits in the context window until a skill is needed. MCP tools are expensive because their full schemas are always present.

---

## Related commands (Claude Code / Copilot CLI)
| Command | What it does |
|---|---|
| `/context` | Shows what's using the context window |
| `/compact` | Summarizes the history to free space (some detail is lost) |
| `/clear` | Clears the history and starts fresh |
| `/mcp` | Lists and manages MCP servers |
| `/skills` | Lists and manages skills (Copilot CLI) |
| `/usage` | Shows token and request usage for the session (Copilot CLI) |

---

## Workflow
1. Start a session and run `/context` to see the **baseline**: what's loaded before you've typed anything.
2. Turn off MCP servers and skills this project doesn't need.
3. Keep **one task per session**. When the task changes, `/clear` or start a new session.
4. Partway through a long task, check `/context` again. If you're nearing the limit, `/compact`, or write a short handoff note and start fresh.

---

## Caveats
- **Don't trim too much.** Removing context the agent actually needs (instructions, a useful tool) leads to worse results and more retries, which wastes *more* tokens.
- **Prompt caching** lowers the cost of a prefix that stays the same (system prompt + tools). Changing tools or MCP servers mid-session can invalidate the cache, so set things up at the **start** of a session.
- `/compact` loses detail. Save important decisions in a file (notes, a spec, an issue) rather than relying only on chat history.

---

## Compaction vs a handoff file (moving to a new session)

| | `/compact` | Handoff file + new session |
|---|---|---|
| How | The harness asks the model to summarize the history, then replaces the history with that summary | You (or the AI) write a short file with the important facts, then `/clear` or start a new chat |
| Same session? | Yes | No, it starts fresh |
| Control over what's kept | Low (the AI decides) | **High** (you choose what's written) |
| Survives closing the tool? | No | **Yes**, it's a file in the repo |
| Token savings | Good | **Best** (the context window starts close to its baseline) |

**Handoff workflow (used in this course):**
1. Ask the AI to update [00-session-handoff.md](00-session-handoff.md) with the current state, decisions and next steps.
2. Start a new session: `/clear` in Copilot CLI or Claude Code, or **New Chat** (`+`) in VS Code.
3. First message in the new session: `Read notes_for_crash_course/00-session-handoff.md and continue.`

See [05-handoff-skill.md](05-handoff-skill.md) for Matt Pocock's `/handoff` skill and when to use it rather than `/compact`.

A `/compact` summary stays inside its own harness. Only a **file** can move to another harness. The handoff file works in Copilot CLI, VS Code Chat and Claude Code alike, because the knowledge is in the **repo**, not in any one tool's chat history (see [02](02-harness-vs-model.md)).

---

## Key takeaway
> Tokens in the context window are paid for on **every turn**. Check them with `/context`, turn off what you don't need, and reset between tasks.
