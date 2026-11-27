# 00 — Session Handoff (read this first in a new session)

Last updated: 2026-11-26

## Who / what
- I'm learning how to build a project with AI, using the AI Coding Crash Course repo ("Cadence", a mini Udemy: React Router + TypeScript + SQLite/Drizzle).
- Tools: VS Code Copilot Chat and **Copilot CLI** (main). Also exploring Claude Code (`~/.claude`).
- Windows, PowerShell 5.1: use `;` between commands, not `&&`.

## Standing instruction for the AI
- Record everything I ask or do in `notes_for_crash_course/` as beginner-friendly study notes.
- Use numbered topic files. Add to an existing file if the topic matches; otherwise create the next number.
- Include the Q&A, exact commands, why things work, caveats and key takeaways.
- Before running a command, show it, explain what it does and what output to expect, and say whether it can change the repo.

## Environment facts
- App: `npm run db:migrate; npm run db:seed; npm run dev` → http://localhost:5173. Stop with Ctrl+C.
- On the corporate network, `npm run request-logger -- --force` fails with `ETIMEDOUT 140.82.113.x:443` (GitHub). Possible fix: `NODE_USE_ENV_PROXY=1` + `HTTPS_PROXY`. Not tested yet.
- Copilot CLI logs: `copilot --log-level all --log-dir .\copilot-logs`. Sessions are in `~/.copilot/session-state/`.

## Notes written so far
| File | Topic |
|---|---|
| [01-running-and-logging.md](01-running-and-logging.md) | Running the app, stopping it, request logger and the ETIMEDOUT proxy problem, VS Code and CLI logs |
| [02-harness-vs-model.md](02-harness-vs-model.md) | The harness is stateful, the model is stateless |
| [03-environment-over-model.md](03-environment-over-model.md) | Improve environment and harness before switching models |
| [04-managing-context-window.md](04-managing-context-window.md) | `/context`, `/compact`, `/clear`, MCP vs skills cost, compaction and handoffs |
| [05-handoff-skill.md](05-handoff-skill.md) | Matt Pocock's `/handoff` skill: moving work between harnesses (Claude → Codex), compact vs clear vs handoff |
| [05-installing-skill-plugins.md](05-installing-skill-plugins.md) | Installing, managing and updating skill plugins in Copilot CLI (why `git pull` doesn't work there) |
| [06-phase-boundary-decision-tree.md](06-phase-boundary-decision-tree.md) | Grilling → Implementation → QA → Review; decision tree: Continue / Clear / Handoff / Subagent / Compact |
| [07-writing-for-agents-skill.md](07-writing-for-agents-skill.md) | Matt Pocock's `writing-for-agents` skill: pointers, context vs cognitive load, progressive disclosure, leading words, pruning |
| [08-maintaining-pointers.md](08-maintaining-pointers.md) | Keeping CLAUDE.md/AGENTS.md pointers accurate; lessons from Matt's `skills` repo |
| [09-auto-memory.md](09-auto-memory.md) | Auto memory: is turning it off worth it? How it loads, steering risks, how to disable |
| [10-grill-spec-tickets-implement-review.md](10-grill-spec-tickets-implement-review.md) | The five-phase workflow (also in `.github/copilot-instructions.md`); Sandcastle as the implement loop |
| [11-addy-agent-skills-relationships.md](11-addy-agent-skills-relationships.md) | Mermaid diagrams: how Addy Osmani's agent-skills relate by phase, full-feature sequence, shortcuts |

## Open items / next steps
- [ ] Find the corporate proxy URL and test the request logger through it.
- [ ] Continue the crash course lessons.
- [ ] Decide where PRDs and tickets (the kanban board) live: repo markdown or GitHub Issues.
