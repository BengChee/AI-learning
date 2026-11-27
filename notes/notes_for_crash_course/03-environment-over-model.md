# 03 — Improve the Environment & Harness Before Switching Models

Date: 2026-11-06

---

## The claim
> It is usually better to improve the **environment and harness** than to switch to a different **model** when an AI agent struggles with a task.

**Mostly true.** Changes to the environment help *every* model. A better model can't fix missing context or slow feedback. It also builds on [02-harness-vs-model.md](02-harness-vs-model.md): the model only knows what the harness gives it, so improve what it's given.

---

## What "environment + harness" means in practice

| Lever | What it gives the agent | Example in this repo |
|---|---|---|
| **Instructions / context** | Project conventions, commands, architecture | [.github/copilot-instructions.md](../.github/copilot-instructions.md) |
| **Feedback loops** | Lets the agent check its own work and fix mistakes | `npm run typecheck`, `npm test` (Vitest with a real in-memory SQLite DB) |
| **Fast, focused tests** | Quick yes/no signal on one change | `npx vitest run app/services/couponService.test.ts` |
| **Skills / prompts** | Reusable workflows (TDD, code review, debugging) | `.agents/skills`, `.claude/skills` |
| **Clear structure** | Easy to find code and know where changes go | Business logic only in `app/services/*Service.ts` |
| **Small, well-scoped tasks** | Less to get wrong in one go | One feature or one bug per task |
| **Observability** | You can see what the agent actually sent and received | [request-logger](../request-logger/README.md), CLI logs ([01](01-running-and-logging.md)) |
| **Sandboxing** | Safe place for the agent to act on its own | `.sandcastle/` |

---

## Why this beats switching models
1. **Benefits carry over.** Good tests and instructions help every model, now and in future.
2. **Feedback beats raw intelligence.** An average model that can run tests and see failures often does better than a strong model working blind.
3. **Errors become clear.** When the environment is solid, you can tell whether a failure came from the model or from the setup.
4. **Lower cost.** A cheaper or faster model can do well in a good environment.
5. **Consistency.** Switching models mid-task changes behaviour and style, and the new model has to process the whole long history again.

---

## When switching models IS the right call
- The task really needs more reasoning ability (tricky algorithms, subtle concurrency, large refactors).
- The task needs a **larger context window** (very large files or many files at once).
- The task needs a capability the current model lacks (e.g. vision or long output).
- Cost or speed matters: send simple, repetitive tasks to a cheaper or faster model.
- You've already improved the environment and the model *still* fails the same way.

---

## Rule of thumb
> **Fix the environment first, then the model.**
> When an agent fails, ask in this order:
> 1. Did it have the right **context**? (instructions, relevant files)
> 2. Could it **check its work**? (tests, typecheck)
> 3. Was the **task small and clear** enough?
> 4. Only then: is the **model** the limit?
