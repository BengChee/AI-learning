# 05 — Matt Pocock's `/handoff` Skill (moving work between harnesses)

Date: 2026-11-08

Source (installed plugin):
- Skill: `~/.copilot/installed-plugins/mattpocock/mattpocock-skills/skills/productivity/handoff/SKILL.md`
- Docs: `~/.copilot/installed-plugins/mattpocock/mattpocock-skills/docs/productivity/handoff.md`
- Experimental version: `skills/in-progress/claude-handoff/SKILL.md`

---

## What it does
`/handoff` turns the current conversation into **one markdown file** that a fresh agent can read to continue the work. You can pass an argument describing what the next session is for: `/handoff implement the coupon feature`.

The skill tells the agent to:
1. Write a summary of the conversation **for the next agent**, tailored to the argument if you gave one.
2. Save it to the **OS temp folder** (`%TEMP%` on Windows, `$TMPDIR` or `/tmp` elsewhere), **not** the workspace.
3. Include a **"Suggested skills"** section naming which skills the next agent should use.
4. **Not copy** content that already exists elsewhere (specs, plans, ADRs, issues, commits, diffs). It references them by path or URL instead.
5. **Redact secrets** (API keys, passwords, personal data).

`disable-model-invocation: true` means the agent will **never run it on its own**. You must type `/handoff`.

---

## The key idea: portability, not compression
> `/handoff` doesn't summarize better than `/compact`. What it gives you is a **file you can carry** somewhere `/compact` can't reach.

The new harness can't see the old one's context. The model is stateless and each harness keeps its own history (see [02](02-harness-vs-model.md)), so a **file** is the only thing both can read.

```mermaid
flowchart LR
    A[Claude Code session<br/>long context] -->|/handoff| F[(handoff.md<br/>in %TEMP%)]
    F -->|"Read this file, then continue"| B[Codex / Copilot CLI<br/>fresh session]
```

---

## When to use it (only 4 situations)

| Situation | Why a file is needed |
|---|---|
| **Switching harness** (Claude → Codex, Claude → Copilot CLI) | The new harness can't see the old context |
| **Moving to a different directory or repo** (e.g. a prototype folder) | The new session starts somewhere else |
| **Sending work to a colleague** | They need something they can read |
| **Forking a side task** found partway through | You keep working; a second agent takes the side task |

**Anything else → use `/compact`** (same harness, same folder, same task).

### Forking: the use people overlook
You **stay** in your session and give a *copy* of the context to a second agent working in parallel.
- Example: in the middle of a design discussion you hit a question only running code can answer. You `/handoff` to a prototype session, get the answer, bring it back, and your original conversation is unchanged.

---

## Compact vs clear vs handoff

| Command | What it keeps | Use when |
|---|---|---|
| **Continue** (do nothing) | Everything (the original conversation) | Still on the same task with room left in the context window. Consider this first. |
| `/compact` | Your **intent**, as a compressed summary in the same harness | Same harness, same folder, end of a phase. **Most common.** |
| `/clear` | **Nothing** | Everything before is disposable (can't be undone) |
| `/handoff` | The work's **ability to move** (a portable file) | Switching harness, folder or person, or forking |

All three turn a **primary source** (the conversation as it happened) into a **secondary source** (a summary). Information is lost each time.

---

## How to hand over
1. In the old session, run `/handoff <what the next session is for>`.
2. **Ask for the file path and save it.** The temp path is long and easy to lose.
3. **Read the document before using it.** Turn unverified claims ("X is done", "Y isn't built") back into assumptions, because the next agent will trust them.
4. If the next session isn't starting soon, or uses a different harness, **copy the file somewhere durable**. Some environments (e.g. Codex) clear temp between sessions, and a reboot can empty it.
5. In the new harness: `Read <path to handoff.md>, then continue.`

**Point to the file; don't paste it into a shell command.** Backticks and `$(...)` in the summary get interpreted by the shell, and the summary is **silently cut short**.

---

## Handoff vs `CLAUDE.md` / `AGENTS.md` / `copilot-instructions.md`
Ask: **"Will this still be true next month?"**
- Yes → put it in the instructions file (loaded in every session).
- No, it's about one piece of work in progress → put it in a handoff.
- If you keep re-explaining the same fact, move it into the instructions file.

---

## How this compares to my notes setup
- My [00-session-handoff.md](00-session-handoff.md) is kept **in the repo** and updated over time. It's more like a progress log than a `/handoff` file.
- Matt's `/handoff` file is **temporary**, for **one** move, and stored in temp **on purpose** because it's a document in transit.
- Both work across harnesses because the information is in a **file**, not in any one harness's chat history.

---

## Signs it worked
- The document is a small fraction of the conversation, with specs and issues linked rather than copied.
- You can read it without the old session open and know what to do next.
- The new agent starts working without asking you to explain the setup again.
- It contains no keys, tokens or passwords.

## Key takeaway
> **`/compact` by default. Use `/handoff` only when the work has to move**: to another harness, folder or person, or to fork a side task.
