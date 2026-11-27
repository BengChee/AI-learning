# Trip Hub: Session Handoff

Updated: 2026-11-27 · Read this first, then `tasks/todo.md`, `SPEC.md`, `docs/JOURNAL.md`.

## Goal
Interview-portfolio project. Paste messy itineraries from several sources; an LLM pipeline (extract, geocode, merge/dedupe) yields one geocoded place list. Also map, transport, bookings, expenses, eval harness. Stack: FastAPI, React (Vite, TS), Postgres, Docker Compose. User is new to React: add short "why" comments in UI code.

## Current state
- Tasks 1-6 and 8 done. Task 7 harness and dataset done but **live baseline pending** (left unchecked on purpose). Tasks 9-14 pending.
- Last commits: `230ae44` Task 8, `a8d82ce` perform-compact skill. All pushed to `origin/master`.
- Working tree clean except untracked `notes/` (never commit it).

## Decisions
- LLM default is Ollama (OpenAI-compatible, `http://localhost:11434/v1`, model `qwen2.5:7b-instruct`, unverified). GitHub Models was retired.
- Layers: `StructuredLLM` -> `CachingBackend` -> `OpenAICompatBackend`; `FakeBackend` for tests.
- Pipeline: extract per source -> geocode -> merge. Thresholds are untuned until the live baseline.
- All tables user-scoped (`DEFAULT_USER_ID`), except `geocode_cache`.
- `evals/` lives in `backend/evals/` (spec says `trip-hub/evals/`).
- Task 8 limits: import is synchronous; re-import appends duplicates; no manual place entry.

## Verified vs not verified
- Verified (last run): backend 67 passed, 1 skipped; ruff and mypy clean; frontend 8 tests, lint and build clean.
- Not verified: real LLM run, live Nominatim, Postgres, Docker Compose, cascade deletes (SQLite). Docker and Ollama are not installed. Oracle eval = 1.0 only proves plumbing. Gold coordinates are estimates and need an OSM spot-check.

## Commands
- Backend (from `trip-hub/backend`): `.\.venv\Scripts\pytest -q`, `ruff check . --fix`, `ruff format .`, `mypy .`, `python -m evals.run [--live] [--model M]`.
- Frontend (from `trip-hub/frontend`): `npm test`, `npm run lint`, `npm run build`.

## Gotchas
- Windows PowerShell 5.1. `create` tool fails if the file exists. `Stop-Process` is blocked: run servers async and use `stop_powershell`.
- Don't import one test module from another (mypy duplicate names). React tests need `cleanup()`; match text with `/^Name/`.
- Ruff: B008 needs `Annotated[..., Depends()]`; ISC004 rejects implicit string concat.
- Git: `git add trip-hub docs/intent`. Commit trailer `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>`.

## Next steps
1. Task 9: Leaflet map, day-coloured markers, flagged places distinct (`TripMap.tsx`, `Trip.tsx`).
2. Task 10 transport (OpenRouteService), 11 bookings, 12 expenses, 13 seed + runs page, 14 README/CI/demo.
3. When Ollama is installed: `ollama pull qwen2.5:7b-instruct`, run the live eval, write the baseline report, close Task 7 and the Pipeline checkpoint.

## Rules
- Follow `C:\Users\bengchee\AI_learning\ideas\.github\copilot-instructions.md`: run `project-journal` after every task (journal in `docs/JOURNAL.md`, update the Summary table, mark the todo).
- Don't invent results; write "Not yet verified" where true.
