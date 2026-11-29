# Trip Hub: Session Handoff

Updated: 2026-11-27 · Read this first, then `tasks/todo.md`, `SPEC.md`, `docs/JOURNAL.md`.

## Goal
Interview-portfolio project. Paste messy itineraries from several sources; an LLM pipeline (extract, geocode, merge/dedupe) yields one geocoded place list. Also map, transport, bookings, expenses, eval harness. Stack: FastAPI, React (Vite, TS), Postgres, Docker Compose. User is new to React: add short "why" comments in UI code.

## Current state
- Tasks 1-6 and 8-12 done. Task 7 harness and dataset done but **live baseline pending** (left unchecked on purpose). Tasks 13-14 pending. "Features" checkpoint (full-flow human review) not yet done.
- Last commits: `9793ecf` Task 12, `2cb33dc` Task 11, `f482aee` Task 10, `9a18ec8` notes, `748ef60` Task 9.
- **Not pushed**: local master is 5 commits ahead of `origin/master`. Working tree clean.
- `notes/` was committed at the user's explicit request (earlier "never commit" rule is superseded).

## Decisions
- LLM default is Ollama (OpenAI-compatible, `http://localhost:11434/v1`, model `qwen2.5:7b-instruct`, unverified). GitHub Models was retired; Copilot cannot serve as the app's LLM. Suggested to the user: a hosted free key (e.g. Gemini, OpenAI-compatible URL, check docs) to unblock the live run; user has not chosen yet.
- Layers: `StructuredLLM` -> `CachingBackend` -> `OpenAICompatBackend`; `FakeBackend` for tests.
- Map: react-leaflet CircleMarkers coloured by day; flagged = bigger dashed black ring. `Import` reports places via optional `onPlacesChange`; `pages/Trip.tsx` composes map, legs, import, bookings, expenses.
- Transport: ORS if `ORS_API_KEY` set, else keyless OSRM demo (driving; walk/cycle estimated), then straight-line fallback (all marked approximate); transit derived from drive and marked approximate; rule-based recommendation; costs are rough USD constants; `route_cache` table.
- Bookings: text and PDF (pypdf) only. **Images rejected with 415** (no OCR/vision); gap vs spec. Manual edit sets confidence to 1.0.
- Expenses: booking costs merged at read time; static rates in `backend/app/data/fx_rates.json` (per USD, illustrative); unknown currencies excluded and flagged. Money is float, rounded at output.
- All tables user-scoped (`DEFAULT_USER_ID`), except `geocode_cache` and `route_cache`. Migrations 0001-0006.
- `evals/` lives in `backend/evals/` (spec says `trip-hub/evals/`).

## Verified vs not verified
- Verified (last run): backend 93 passed, 1 skipped; ruff and mypy clean; frontend 17 tests, lint and build clean. Expense totals match a hand calculation on test data.
- Not verified: any real LLM run, live Nominatim, live OSRM/ORS, Postgres, Docker Compose, browser rendering of the map and tiles, cascade deletes (SQLite only). Docker and Ollama are not installed. Oracle eval = 1.0 only proves plumbing. Gold coordinates need an OSM spot-check. Expenses section does not refresh when a booking is added until reload.

## Commands
- Backend (from `trip-hub/backend`): `.\.venv\Scripts\pytest -q`, `ruff check . --fix`, `ruff format .`, `mypy .`, `python -m evals.run [--live] [--model M]`.
- Frontend (from `trip-hub/frontend`): `npm test`, `npm run lint`, `npm run build`.
- Native run (untested): backend with `DATABASE_URL=sqlite:///./dev.db`, `alembic upgrade head`, `uvicorn app.main:app`; frontend `npm run dev`.

## Gotchas
- Windows PowerShell 5.1. `create` tool fails if the file exists (use `edit`). `Stop-Process` is blocked: run servers async and use `stop_powershell`.
- Don't import one test module from another (mypy duplicate names). React tests need `cleanup()`; match text with `/^Name/`.
- Ruff: B008 needs `Annotated[..., Depends()]`; ISC004 rejects implicit string concat. oxlint: no setState synchronously in effects; only export components from component files.
- SQLAlchemy: a column named `date` shadows the `date` type in annotations; use `import datetime as dt`.
- Git: `git add trip-hub docs/intent`. Commit trailer `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>`.

## Next steps
1. Ask the user which LLM they chose (hosted key or Ollama)  (ORS key is now optional); set `.env` (never commit it), run the live smoke test (`RUN_LIVE=1`), then the live eval baseline and close Task 7 and the Pipeline checkpoint.
2. "Features" checkpoint: full-flow review with the user (see commands above); optionally write a seed script (overlaps Task 13) so the map, legs and totals can be checked without an LLM.
3. Task 13 seed data and runs page, Task 14 README/CI/demo.
4. Push to `origin/master` when the user agrees.

## Rules
- Follow `C:\Users\bengchee\AI_learning\ideas\.github\copilot-instructions.md`: run `project-journal` after every task (journal in `docs/JOURNAL.md`, update the Summary table, mark the todo).
- Don't invent results; write "Not yet verified" where true.
