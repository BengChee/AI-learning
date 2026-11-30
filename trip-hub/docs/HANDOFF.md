# Trip Hub: Session Handoff

Updated: 2026-11-29 · Read this first, then `tasks/todo.md`, `SPEC.md`, `docs/JOURNAL.md`.

## Goal
Interview-portfolio project. Paste messy itineraries from several sources; an LLM pipeline (extract, geocode, merge/dedupe) yields one geocoded place list. Also map, transport, bookings, expenses, eval harness. Stack: FastAPI, React (Vite, TS), Postgres, Docker Compose. User is new to React: add short "why" comments in UI code.

## Current state
- Tasks 1-12 done, with Task 7's live baseline and 42 LLM recordings included in this change. All configured aggregate eval targets met; Tasks 13-14 and human Pipeline/Features reviews remain open.
- Latest changes: live Qwen baseline and confirmed removal of 14 crash-course notes, following `cfbf509` (routing fallback docs). Use `git log` for current commit IDs.
- Publication target confirmed by the user: existing `origin/master`, not a new `main` branch. `.env` and the local geocoder database remain ignored; fresh checkouts still need Nominatim for live geocoding.
- `notes/` was committed at the user's explicit request (earlier "never commit" rule is superseded).

## Decisions
- LLM: installed local Ollama, OpenAI-compatible `http://localhost:11434/v1`, model `qwen2.5:7b-instruct`; live smoke test and baseline completed. The CLI assistant model is separate from the app's runtime model. `trip-hub/.env` exists and is gitignored; keep it private.
- Layers: `StructuredLLM` -> `CachingBackend` -> `OpenAICompatBackend`; `FakeBackend` for tests.
- Map: react-leaflet CircleMarkers coloured by day; flagged = bigger dashed black ring. `Import` reports places via optional `onPlacesChange`; `pages/Trip.tsx` composes map, legs, import, bookings, expenses.
- Transport: ORS if `ORS_API_KEY` set, else keyless OSRM demo (driving; walk/cycle estimated), then straight-line fallback (all marked approximate); transit derived from drive and marked approximate; rule-based recommendation; costs are rough USD constants; `route_cache` table.
- Bookings: text and PDF (pypdf) only. **Images rejected with 415** (no OCR/vision); gap vs spec. Manual edit sets confidence to 1.0.
- Expenses: booking costs merged at read time; static rates in `backend/app/data/fx_rates.json` (per USD, illustrative); unknown currencies excluded and flagged. Money is float, rounded at output.
- All tables user-scoped (`DEFAULT_USER_ID`), except `geocode_cache` and `route_cache`. Migrations 0001-0006.
- `evals/` lives in `backend/evals/` (spec says `trip-hub/evals/`).

## Verified vs not verified
- Prior checks: backend 99 passed, 1 skipped; ruff/mypy clean; frontend 17 tests, lint/build clean. Ollama live smoke test passed separately.
- Live baseline: 15 itineraries / 30 sources; extraction F1 0.972, geocode 0.868, merge F1 0.915, schema validity 1.000. See `backend/evals/results/qwen2.5_7b-instruct.md`. Rerun reused caches; 1801.6s is summed uncached LLM latency, not a cold-run benchmark.
- Risks: Nishiki Market and West Lake were confidently geocoded thousands of kilometres away. Some extraction errors reflect incomplete gold labels; coordinates still need spot-checking. Do not equate aggregate target attainment with production readiness.
- Not verified: live OSRM/ORS from the app, Postgres, Docker Compose, browser map/tiles, cascade deletes on Postgres. Docker is not installed. Expenses section does not refresh when a booking is added until reload.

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
1. Review the live baseline's wrong-location matches and label gaps with the user. Keep the Pipeline checkpoint open until human review.
2. "Features" checkpoint: full-flow review with the user (see commands above); optionally write a seed script (overlaps Task 13) so the map, legs and totals can be checked without an LLM.
3. Task 13 seed data and runs page, Task 14 README/CI/demo.

## Rules
- Follow `C:\Users\bengchee\AI_learning\ideas\.github\copilot-instructions.md`: run `project-journal` after every task (journal in `docs/JOURNAL.md`, update the Summary table, mark the todo).
- Don't invent results; write "Not yet verified" where true.
