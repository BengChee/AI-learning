---
name: perform-compact
description: Captures the current session state in a handoff file and guides the user to compact or restart the session. Use ONLY when the user says exactly "Perform Compact". Do not trigger on any other wording.
---

# Perform Compact

Trigger: the user message is "Perform Compact" (case-insensitive). Never run this skill otherwise.

A skill cannot run `/compact` or `/clear` itself, because those are CLI slash commands the user types. This skill does the part the AI can do (save state to a file) and tells the user the exact next steps.

Why a file, not only `/compact`: a compact summary is lossy and stays inside one harness. A handoff file in the repo survives closing the tool, gives the user control over what is kept, and starts the new session closest to the baseline context (see `notes/notes_for_crash_course/04-managing-context-window.md`).

## Steps

1. **Check state.** Run `git status --short` and `git log --oneline -5`. Note uncommitted work. Do not commit unless the user asked.
2. **Write the handoff file.** Overwrite `docs/HANDOFF.md` inside the active project folder (for example `trip-hub/docs/HANDOFF.md`). Keep it under ~60 lines, with these sections:
   - **Goal**: one or two lines on what the project is.
   - **Current state**: tasks done, in progress, last commit hash, uncommitted changes.
   - **Decisions made**: choices and their reasons (so they are not re-litigated).
   - **Verified vs not verified**: what was actually run and passed, and what was not.
   - **Commands**: test, lint, build and run commands that work.
   - **Gotchas**: tooling quirks, files never to commit.
   - **Next steps**: ordered, starting with the very next action.
   - **Rules to follow**: instruction files and skills to apply (for example `project-journal` after each task).
   Link to durable files (SPEC, plan, todo, journal) instead of copying them.
3. **Run the journal rule** if the project requires it and a task just finished (`project-journal`).
4. **Tell the user the next step**, briefly:
   - Same session, keep a summary: type `/compact`.
   - Fresh start (recommended, best token saving): type `/clear` or open a new session with `copilot`.
   - First message in the new session:
     `Read <project>/docs/HANDOFF.md, then <project>/tasks/todo.md, and continue with the next step.`
   - Optional: `/context` shows the new baseline.

## Rules
- Record only facts you verified. Write "Not yet verified" otherwise.
- Never put secrets or personal data in the handoff file.
- Do not start new work after writing the handoff. Stop and let the user compact or restart.
