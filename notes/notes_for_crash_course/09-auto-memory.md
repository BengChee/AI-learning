# 09 — Auto Memory: Turn It Off? (claim checked against the docs)

Date: 2026-11-10

Source: Claude Code docs, "How Claude remembers your project" (https://code.claude.com/docs/en/memory)

---

## The claim
> "Turn off auto memory so the context window doesn't keep growing with redundant stuff."

## Verdict: **partly true**. The conclusion is reasonable, but the reasoning needs correcting.

| Part of the claim | True? | Why |
|---|---|---|
| "Auto memory adds to the context window" | ✅ True | `MEMORY.md` (first **200 lines / 25KB**) is loaded at the start of **every** session and sent with every request |
| "It **keeps increasing**" | ⚠️ Partly | Within a session it's a **fixed** amount loaded once. The thing that grows during a session is the **conversation history** ([02](02-harness-vs-model.md), [04](04-managing-context-window.md)). **Across sessions**, though, the memory file does grow as Claude adds notes, up to the 200-line cap |
| "With **redundant** stuff" | ⚠️ Can be | Claude is told to skip what's in the code or in `CLAUDE.md`. But notes can still go **stale** (sediment), **overlap** with your instruction files, or be **irrelevant** to the current task |
| "So turn it off" | ✅ Often a good choice | Mainly for **steering quality**, not token count (see below) |

---

## How auto memory works (Claude Code)
- **On by default** in local sessions.
- Claude writes notes on its own into `~/.claude/projects/<project>/memory/`:
  - `MEMORY.md`: an **index**, one line per memory, **loaded every session** (first 200 lines or 25KB)
  - topic files (`feedback_testing.md`, etc.): **not** loaded at start; read only when needed (progressive disclosure)
- Memory types: `user`, `feedback` (your corrections), `project` (deadlines, decisions), `reference` (external links).
- Messages like "Saved 2 memories" / "Recalled 2 memories" mean it's reading or writing. Those reads and writes are **tool calls that also add to the current session's history**.
- Not loaded into subagents (except forks).

| | `CLAUDE.md` | Auto memory |
|---|---|---|
| Who writes it | **You** | **Claude** |
| Reviewed? | Yes (it's in git, appears in diffs) | No, unless you open `/memory` and check |
| Loaded | Every session (whole file) | Every session (first 200 lines of `MEMORY.md`) |

---

## The real argument for turning it off: steering, not tokens
The few hundred tokens are a small cost. The bigger problems connect to the pruning tests ([07](07-writing-for-agents-skill.md)):

1. **Breaks single source of truth.** Instructions now live in **two** places (`CLAUDE.md` *and* memory). If they conflict, the docs say Claude "may pick one arbitrarily".
2. **Unreviewed sediment.** Memory is written by the AI, outside git and outside code review. A correction that was true last month stays loaded after it stops being true.
3. **Implicit steering.** Behaviour changes because of a file you didn't write and may not know exists. That's harder to debug and less predictable.
4. **Not portable.** It's local to one machine and one harness (Claude Code). A colleague, CI, or Codex never sees it.

## The case for keeping it on
- It captures **corrections you'd otherwise repeat**, with no effort.
- It's capped (200 lines) and Claude is reminded to keep it short.
- For solo, casual use, the convenience can be worth it.

**Middle ground:** keep it on but **audit it regularly** (`/memory` → open the folder → prune), or turn it off and **write durable lessons into `CLAUDE.md` yourself**. The docs say: add to `CLAUDE.md` when Claude makes the same mistake twice, or you repeat the same correction.

---

## How to turn it off (Claude Code)
| Scope | How |
|---|---|
| Interactive | `/memory` → auto memory toggle (saves `autoMemoryEnabled` in `~/.claude/settings.json`) |
| One project | `.claude/settings.json` → `{ "autoMemoryEnabled": false }` |
| Environment variable | `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` |

Check what's loaded with `/context all` (listed under **Memory files**). Existing memory files stay on disk after you turn it off. Delete them in `/memory` if you don't want them.

Other harnesses have similar features (e.g. VS Code Copilot's memory tool, whose user memory is auto-loaded every turn). Check each tool's settings. The same reasoning applies.

---

## A real example from this course
My VS Code Copilot **user memory** contains AI-course notes (OpenAI SDK, guardrails, Lab 4). Those notes are loaded on **every turn of this unrelated repo**. That's exactly the "irrelevant always-loaded context" problem. Fix: prune it, move it to a scoped location, or turn user memory off.

## Key takeaway
> Auto memory is **unreviewed, always-loaded steering written by the AI**. The token cost is small; the risk is **conflicting or stale instructions**. Prefer **explicit, reviewed** files (`CLAUDE.md`, skills). Turn auto memory off, or audit and prune it regularly.
