# 07 — The `writing-for-agents` Skill (how to write skills, AGENTS.md, steering docs)

Date: 2026-11-09

Source: `~/.copilot/installed-plugins/mattpocock/mattpocock-skills/skills/productivity/writing-for-agents/`
- `SKILL.md`: rules for any document an agent reads
- `SKILL-MECHANICS.md`: extra rules when the document is a **skill**

**My rule:** use this skill whenever I (or the AI) write something an agent will read: skills, `AGENTS.md` / `CLAUDE.md` / `copilot-instructions.md`, instruction or steering files, prompts, handoff docs.

---

## What it does (one line)
> It's a reference for making agent documents **predictable**: the agent should follow the same *process* every run, while spending as few always-loaded tokens as possible.

---

## Core concepts

### 1. Context pointers
A **pointer** is a short line kept in context that says *what* some other material is and *when* to load it. Examples: a skill's `description`, or a line in `AGENTS.md` like "see docs/testing.md when writing tests".
- The **wording** of the pointer decides whether the agent ever reaches the material. A weak pointer is a reliability bug.
- Put the key trigger word **first**.
- Use **one trigger per distinct case**. Synonyms for the same case just waste tokens.
- Don't repeat in the pointer what the body already says.

### 2. Two costs ("loads")
| Load | Who pays | Example |
|---|---|---|
| **Context load** | The agent: tokens and attention on **every turn** | `AGENTS.md` lines, skill descriptions |
| **Cognitive load** | **You**: remembering which docs exist and when to use them | User-invoked skills you must remember to type |

Material behind a pointer costs only the pointer's line. Material with no pointer relies entirely on *you* remembering it.

### 3. Information hierarchy (where each piece goes)
Documents contain **steps** (ordered actions) and **reference** (rules and facts looked up when needed). Rank by how urgently the agent needs it:
1. **Steps in the file**: what to do, in order.
2. **Reference in the file**: looked up when needed.
3. **Reference in a separate file** behind a pointer: loaded only when needed.

- **Progressive disclosure:** move material down this ladder to keep the top readable. *Test:* keep in the file what **every** case needs; move out what only **some** cases need.
- **Keep related things together:** a concept's definition, rules and caveats sit under one heading, not scattered.
- **Sprawl** is the failure mode: a document too long even if every line is valid. Fix it by moving material out and splitting.

### 4. Steps need clear "done" conditions
Each step should end with a **completion criterion**:
- **Clarity:** can the agent tell when it's done? Vague endings ("once you understand it") lead to **stopping too early**, because the agent is pulled toward the next steps.
  - Fix: make the criterion sharper first. If it can't be sharpened, hide the later steps behind a real context boundary (a subagent or a handoff).
- **Demand:** "**every** modified model accounted for" forces more thorough work than "produce a change list".
- Best: **checkable + exhaustive**.

### 5. When to split a document
- **By sequence:** if later steps tempt the agent to rush the current one, split them into a separate document.
- **By invocation** (skills only): split off a separate skill only if it needs its own trigger word, or another skill must reach it.

### 6. Leading words
Use a **single word the model already understands** to pull in a whole set of behaviour cheaply:
- "fast, deterministic, low-overhead" → *tight* (a tight loop)
- "a test you trust reproduces the bug" → *red*
- Prefer existing words over invented ones (invented words need defining).
- Using the same word in your prompts, docs and code helps the agent connect them.

**Avoid negation:** "Don't do X" puts X in the agent's mind and can make it *more* likely. Say what you **do** want ("write one-line comments"). Use a prohibition only as a hard guardrail, paired with the positive instruction.

### 7. Pruning: three tests every line must pass
Each line in an agent document costs context on **every turn**. A line that fails **any** of these three tests isn't worth that cost, so remove it. Less noise means the lines that matter get more of the agent's attention, which **improves steering**.

| Test | Question to ask | Fails when | Fix |
|---|---|---|---|
| **1. Single source of truth** | Is this meaning stated in **one** place only? | The same rule is in `CLAUDE.md` *and* `AGENTS.md`; or the doc repeats what `package.json`, config or `--help` already says (a **cache**) | Keep one authoritative copy; elsewhere, **point** to it. Only write down what the agent *can't* find by looking (unwritten conventions, *why* a choice was made, gotchas) |
| **2. Sediment (relevance)** | Is this **still true and still relevant** today? | It was true once (old command, renamed folder, removed feature), or it never affected the task | Delete it, or update it if the behaviour still matters |
| **3. No-op** | Does this line **change behaviour** compared with what the model does by default? | "Be helpful", "write clean code", "be thorough" (the model already does this) | Delete the **whole sentence**. If the behaviour really needs a push, use a **stronger leading word** (*relentless* rather than *thorough*) |

**Why duplicates become "wrong info":** when two copies exist, one gets updated and the other doesn't. The agent then sees two conflicting instructions and may follow the stale one.

**Why sediment builds up:** adding a line feels safe and removing one feels risky, so stale layers pile up. Shorter documents are easier to keep relevant.

**Settling a no-op dispute:** whether a line is a no-op depends on the **model**, not on who's reading. Settle it by **running** the document with and without the line, not by debating.

#### Pruning pass (run on `CLAUDE.md` / `AGENTS.md` / `copilot-instructions.md` / skills)
1. For each line, ask the three tests in order: **duplicate? stale? no-op?**
2. Any failure → delete, or replace it with a pointer to the single source.
3. Check that the remaining pointers resolve (see [08](08-maintaining-pointers.md)).
4. Run a real task to confirm behaviour didn't get worse.
5. Repeat whenever the project changes (renames, new tooling, removed features).

**Example in this repo:** `.github/copilot-instructions.md` lists `npm` commands. If a script is renamed in `package.json` and the instructions aren't updated, that line becomes **sediment** *and* a **stale cache**. Either keep it in sync, or keep only the non-obvious commands and leave the rest to `package.json`.

---

## Skill-specific mechanics (`SKILL-MECHANICS.md`)

| | **Model-invoked** | **User-invoked** |
|---|---|---|
| Frontmatter | Has a `description` (written for the model, with triggers) | `disable-model-invocation: true` |
| Who can fire it | The agent on its own, other skills, **and** you | **Only you**, by typing its name |
| Cost | Description always loaded (**context load**) | Zero context load, but **you** must remember it (**cognitive load**) |
| Use when | The agent or another skill must reach it on its own | It's only ever run by hand (e.g. `/handoff`) |

- Reference shared by several **model-invoked** skills can live in one model-invoked "reference" skill.
- Reference shared by **user-invoked** skills must go in a **plain file** outside the skill system.
- **Router skill:** when you have too many user-invoked skills to remember, make one user-invoked skill that lists the others and when to use each. It can only *suggest* them; it can't run them.

### Choosing between them

```mermaid
flowchart TD
    A{Must the agent start it on its own<br/>when a situation comes up?} -- Yes --> M[Model-invoked]
    A -- No --> B{Must another skill<br/>be able to call it?}
    B -- Yes --> M
    B -- No --> U[User-invoked<br/>disable-model-invocation: true]
```

| Use **model-invoked** when... | Use **user-invoked** when... |
|---|---|
| The trigger is a **situation** the agent can notice ("a bug is reported", "writing a test", "editing AGENTS.md") | The trigger is **your decision** about timing ("I'm done with this phase, hand off now") |
| Running it at the wrong time is harmless or helpful | Running it at the wrong time is **disruptive** (ends a session, writes files, starts a long workflow) |
| It holds **shared reference** other skills need | It's a **ritual** you run deliberately |
| Examples: `tdd`, `diagnosing-bugs`, `writing-for-agents`, `grilling` | Examples: `handoff` (`disable-model-invocation: true`), `claude-handoff` |

**How the description changes**
- Model-invoked: the description is written for the **agent** and lists triggers. Start with the key word, one trigger per case.
  `description: Diagnosis loop for hard bugs. Use when the user says "debug this", or reports something broken/throwing/slow.`
- User-invoked: the description is a one-line summary for **you**, with no trigger list.
  `description: Compact the current conversation into a handoff document.`

**Other harnesses:** Codex uses `agents/openai.yaml` → `policy.allow_implicit_invocation: false` for the same effect (seen in Matt's `handoff` skill).

**Pitfalls**
- Too many model-invoked skills → many descriptions always loaded → less room in the context window and more misfires. Each one should justify its place.
- Too many user-invoked skills → you forget they exist → use a **router skill**.
- A model-invoked skill that never fires usually has a **weak description**. Sharpen its trigger words before anything else.

---

## Quick checklist before saving any agent document
- [ ] Is every always-loaded line worth paying for on every turn?
- [ ] Does each pointer start with its trigger word, with one trigger per case?
- [ ] Is anything only *some* cases need moved into a separate file?
- [ ] Does every step have a checkable "done" condition?
- [ ] Are long phrases replaced by leading words?
- [ ] Are instructions phrased positively?
- [ ] Is there anything that duplicates the environment, is out of date, or is a no-op? Delete it.
- [ ] Skill: model-invoked or user-invoked? Is the frontmatter set to match?

## Key takeaway
> Every line an agent reads has a cost. Write **sharp pointers**, keep the **top short**, move details out, use **leading words**, say what to **do** (not what to avoid), and **delete** anything the environment or the model's defaults already cover.
