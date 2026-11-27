# 10 — The Five-Phase Workflow: Grill → Spec → Tickets → Implement → Review

Date: 2026-11-11

## What I decided
When we start working on something (an app, feature or refactor), the process is:

```mermaid
flowchart LR
    G[1. Grill<br/>idea → agreed plan] --> S[2. Spec<br/>PRD markdown file] --> T[3. Tickets<br/>with blocking relationships] --> I[4. Implement<br/>AFK agent loop] --> R[5. Review<br/>human QA plan]
    R -. bugs / changes .-> T
```

| # | Phase | Input | Output (artifact) | Done when |
|---|---|---|---|---|
| 1 | **Grill** | A rough idea | Shared understanding | I confirm goal, scope and edge cases |
| 2 | **Spec** | Grilling conversation | PRD: destination, user stories, implementation notes | I approve the file |
| 3 | **Tickets** | PRD | Vertical-slice tickets, each with acceptance criteria + "blocked by" | Every user story maps to a ticket |
| 4 | **Implement** | PRD + tickets | Commits (tests + typecheck pass) | No tickets left |
| 5 | **Review** | Finished work | QA plan for a human | Every user story has a QA step |

## Where it's recorded
- Added a **Workflow** section to [.github/copilot-instructions.md](../.github/copilot-instructions.md), so every Copilot session in this repo follows it.
- Written using the `writing-for-agents` skill ([07](07-writing-for-agents-skill.md)): numbered **steps**, each ending on a **completion criterion** ("Done when..."), so the agent can't drift into the next phase early (avoids *premature completion*).

## Why each phase exists
1. **Grill**: turns a vague idea into decisions *before* any code. Cheapest place to find mistakes.
2. **Spec**: writes the decisions to a **file**, so the chat becomes disposable. You can `/clear` and start implementing from the file ([06](06-phase-boundary-decision-tree.md), insight 2).
3. **Tickets**: small tickets fit the **smart zone** (one ticket per session/iteration). "Blocked by" tells the loop which ticket can be picked next.
4. **Implement**: tickets are well-scoped and have feedback loops (`npm test`, `npm run typecheck`), so an agent can run **AFK** ([03](03-environment-over-model.md)).
5. **Review**: the agent's tests prove the code works as *it* understood it. A human QA plan checks it does what *I* meant.

## How phase 4 works in this repo: Sandcastle
- `.sandcastle/main.ts` runs Claude Code in a Docker sandbox, in a loop (`maxIterations: 3`).
- Each iteration gets [.sandcastle/prompt.md](../.sandcastle/prompt.md): the PRD + the plan/tickets, "work on ONE task only", run tests and typecheck, then commit.
- The loop stops when the agent outputs `<promise>NO MORE TASKS</promise>`.
- Usage: `main.ts <prd> <plan>`. There is no npm script for it yet.

## Mapping to phase boundaries ([06](06-phase-boundary-decision-tree.md))
| Boundary | Typical choice |
|---|---|
| Grill → Spec | **Continue** (the spec needs the grilling context) |
| Spec → Tickets | **Continue** or **/clear** (the PRD file holds everything) |
| Tickets → Implement | **/clear**; the loop starts each iteration with a fresh context anyway |
| Implement → Review | **/clear**, then build the QA plan from the PRD + git log |

## When something doesn't match the plan: re-plan
If I find something that doesn't match the plan (during implementation or review), I don't patch individual tickets. I go back to the spec:

```mermaid
flowchart LR
    D[Drift found] --> C[1. Close<br/>unimplemented tickets] --> G[2. Re-grill<br/>/grill-me → update PRD] --> T[3. Regenerate<br/>/to-tickets] --> I[4. Resume<br/>/implement]
```

| # | Step | Command | Note |
|---|---|---|---|
| 1 | Close the tickets that haven't been implemented yet | (manual) | Already-implemented tickets stay; their code is in git |
| 2 | Change the spec: describe what I want changed and get grilled on it | `/grill-me` | Done when I approve the revised PRD |
| 3 | Regenerate tickets from the new PRD | `/to-tickets` | Only for work that isn't done yet |
| 4 | Continue implementing | `/implement` | Same AFK loop as phase 4 |

**Why:** the **PRD is the single source of truth** ([07](07-writing-for-agents-skill.md)). If I edit tickets directly, the PRD and tickets disagree, and the agent (which reads both) gets conflicting instructions. Fixing the spec first and regenerating keeps them in sync.

**Caveat:** `/grill-me`, `/to-tickets` and `/implement` are Matt Pocock skill commands. They are **not installed in this repo yet** (`.agents/skills` and `.claude/skills` have no `SKILL.md`). The installed `grilling` skill covers step 2. Install the others before relying on them.

Also recorded in [.github/copilot-instructions.md](../.github/copilot-instructions.md) under **Workflow**.

## Open questions
- Where do tickets live (the "kanban board")? Options: a markdown file in the repo (what Sandcastle reads today), or GitHub Issues. Not decided yet.
- Where should PRDs be saved (folder/naming)? Not decided yet.

## Key takeaway
> **Grill → Spec → Tickets → Implement → Review.** Each phase produces a file, so the next phase can start from a clean context. Humans own the decisions (grill, spec approval, QA); the agent owns the AFK loop.
