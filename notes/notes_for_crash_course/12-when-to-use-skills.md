# When to Use Skills During Development

Source: a Q&A from the Trip Hub session, plus the `using-agent-skills` guide skill (addy-agent-skills plugin). See also `11-addy-agent-skills-relationships.md` for the diagrams.

## Q1. Were the Addy Osmani skills and agents used to build the project?

**No, mostly not.** Tasks 9 to 12 were built without invoking any of `incremental-implementation`, `test-driven-development`, `spec-driven-development` or `code-review-and-quality`. No sub-agents were used. The only skill invoked was `perform-compact`, because the user triggered it. Journal entries were written by hand, not through a `project-journal` skill.

What was followed instead was the project's own workflow:
- the plan in `tasks/todo.md` and the spec
- small vertical slices, one task at a time
- tests, lint and build before each commit
- a journal entry and a todo update after each task
- the handoff file in `trip-hub/docs/HANDOFF.md`

Lesson: a workflow that is only "available" is not "applied". Skills are used when the agent matches them, when the user names them, or when an always-loaded instruction file says so.

## Q2. How do I know when to use skills? Should I make a router skill?

**You do not need a new router skill.** `using-agent-skills` is already the router. It is a meta-skill: it holds a decision tree that maps the situation to the skill to use. Every skill also has a "Use when..." description that the agent matches against your request.

### The decision tree (from `using-agent-skills`)

| Situation | Skill |
|---|---|
| Do not know what you want yet | `interview-me` |
| Rough concept, need variants | `idea-refine` |
| New project, feature or change | `spec-driven-development` |
| No quality bar written down | `constraint-driven-development` |
| Have a spec, need tasks | `planning-and-task-breakdown` |
| Implementing code | `incremental-implementation` |
| ... UI work | `frontend-ui-engineering` |
| ... API work | `api-and-interface-design` |
| ... need doc-verified code | `source-driven-development` |
| ... high stakes or unfamiliar code | `doubt-driven-development` |
| Writing or running tests | `test-driven-development` (browser: `browser-testing-with-devtools`) |
| Something broke | `debugging-and-error-recovery` |
| Reviewing code | `code-review-and-quality` (too complex: `code-simplification`; security: `security-and-hardening`; speed: `performance-optimization`; a11y: `accessibility-engineering`) |
| Committing or branching | `git-workflow-and-versioning` |
| CI/CD work | `ci-cd-and-automation` |
| Docs or ADRs | `documentation-and-adrs` |
| Logs, metrics, alerts | `observability-and-instrumentation` |
| Deploying | `shipping-and-launch` |

### Shortcuts

- **Bug fix:** `debugging-and-error-recovery` then `test-driven-development` then `code-review-and-quality`.
- **New feature:** `spec-driven-development`, `planning-and-task-breakdown`, `incremental-implementation`, `test-driven-development`, `code-review-and-quality`, `shipping-and-launch`.
- **Unclear request:** `interview-me`, `idea-refine`, then the feature path.

Not every task needs every skill. Small tasks can skip steps.

### Behaviours that apply under every skill

These come from `using-agent-skills` and apply at all times:
1. Surface assumptions before non-trivial work.
2. Stop and ask when requirements conflict, instead of guessing.
3. Push back when an approach has clear problems.
4. Enforce simplicity: prefer the boring, obvious solution.
5. Keep scope tight: do not refactor or delete things you were not asked to touch.
6. Verify, do not assume: a task is done only with evidence (tests, build output, runtime data).

The project-wide bar is the Definition of Done in the plugin's `references/shared/definition-of-done.md`: tests pass, no regressions, behaviour verified at runtime, docs updated. (Not yet read in full during this session.)

## Q3. How do I make sure the right skill runs at the right time?

Three levers, from least to most reliable:

1. **Trust the description match.** The agent may pick a skill that fits your request. It can also skip one it thinks does not apply, so do not rely on this alone.
2. **Name the skill in your message.** Example: "Use `code-review-and-quality` on the last 4 commits." Best at checkpoints and before pushing, when you care about the process.
3. **Put rules in the always-loaded instruction file.** Instructions are loaded every session, so they are more dependable than the agent choosing a skill.

### Draft lines for `ideas\.github\copilot-instructions.md`

The file originally contained only the `project-journal` rule. The lines below were applied on 2026-11-27 to `C:\Users\bengchee\AI_learning\ideas\.github\copilot-instructions.md` (outside this repo and not under git, so there is no commit for it):

```markdown
## Skills to apply

- Before starting a task from `tasks/todo.md`, state your assumptions, then use
  `incremental-implementation`: build one thin vertical slice, test it, then expand.
- Write the failing test first for logic and bug fixes (`test-driven-development`).
- When a test, build or lint step fails, use `debugging-and-error-recovery`
  before changing code. Find the cause; do not weaken or skip the check.
- Before a phase checkpoint or a push, run `code-review-and-quality` on the changes.
- Before publishing the repo, run `security-and-hardening` (file uploads, CORS,
  secrets, dependency audit).
- Use `source-driven-development` when using a library API you are not sure about,
  and check the official docs.
- Keep `project-journal` after every task, and keep `docs/HANDOFF.md` current.
- Do not state a result as verified unless it was run. Write "Not yet verified" otherwise.
```

Notes on the draft:
- Keep it short. Long instruction files get diluted. Pick the 4 to 6 rules you care about most.
- "Do not weaken or skip the check" is the failure mode `constraint-driven-development` is built for. Consider that skill if the agent starts silencing lint or deleting tests to get to green.
- If the agent still skips a rule, name the skill in the prompt that turn and tighten the wording.

## Q4. Which skills fit the remaining Trip Hub work?

| Work | Skills worth invoking |
|---|---|
| "Features" checkpoint (full-flow review) | `code-review-and-quality`; the `code-review` agent for a branch-wide pass |
| Task 13 seed data and runs page | `test-driven-development`, `incremental-implementation` |
| Task 14 README, CI, demo | `ci-cd-and-automation`, `documentation-and-adrs`, `shipping-and-launch` |
| Before publishing | `security-and-hardening` (or the `security-review` agent): uploads, CORS, secrets in the repo |
| Live LLM run goes wrong (bad JSON, rate limits) | `debugging-and-error-recovery` |
| Unfamiliar library behaviour (Leaflet, ORS, pypdf) | `source-driven-development` |
| Recording design choices | `documentation-and-adrs` (the journal already does part of this) |

## Takeaways

- The skills are only as good as the moment they are triggered. Decide at the start of a task which ones apply, using the table above.
- `using-agent-skills` is the router; an instruction file is the enforcer.
- Skills add process and checks, not extra knowledge of your project. They cost tokens, so use the lightest path that fits the task (a bug fix needs three skills, not sixteen).
