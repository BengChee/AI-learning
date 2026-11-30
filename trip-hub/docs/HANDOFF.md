# Trip Hub: Session Handoff

Updated: 2026-11-30 · Read this first, then `tasks/todo.md`, `SPEC.md`, `docs/JOURNAL.md`.

## Goal
Interview-portfolio project. Paste messy itineraries from several sources; an LLM pipeline (extract, geocode, merge/dedupe) yields one geocoded place list. Also map, transport, bookings, expenses, eval harness. Stack: FastAPI, React (Vite, TS), Postgres, Docker Compose. User is new to React: add short "why" comments in UI code.

## Current state
- Completion pass approved: CI/dependency changes and additive schema changes.
  No Docker/system-tool installation or model downloads. Geocoding guards now
  flag remote unqualified matches and use trip-region context; 148 backend tests
  passed / 1 skipped with lint/format/types clean. Historical live scores unchanged.
- Tasks 1-12 done, with Task 7's live baseline and 42 LLM recordings included in this change. All configured aggregate eval targets met; Tasks 13-14 and human Pipeline/Features reviews remain open.
- Latest work: selecting a recommended route refreshes Getting around in its stop order, after the top-three optimizer, React refresh and mouse-wheel zoom. New work is committed locally, not pushed; use `git log` for current IDs. Feature contract: `SPEC-route-recommendations.md`.
- Publication target confirmed by the user: existing `origin/master`, not a new `main` branch. `.env` and the local geocoder database remain ignored; fresh checkouts still need Nominatim for live geocoding.
- `notes/` was committed at the user's explicit request (earlier "never commit" rule is superseded).
- Existing `backend/dev.db` is untracked and was left untouched. Do not include it in a commit.

## Decisions
- LLM: installed local Ollama, OpenAI-compatible `http://localhost:11434/v1`, model `qwen2.5:7b-instruct`; live smoke test and baseline completed. The CLI assistant model is separate from the app's runtime model. `trip-hub/.env` exists and is gitignored; keep it private.
- Layers: `StructuredLLM` -> `CachingBackend` -> `OpenAICompatBackend`; `FakeBackend` for tests.
- UI stays on React: light cream/forest palette, shared CSS tokens, trip sidebar, desktop itinerary/map split, stacked mobile sections, native labelled controls. No new UI dependencies. Reference rationale is in the journal's React UI refresh entry.
- Map: react-leaflet CircleMarkers coloured by day; flagged = bigger dashed black ring. Mouse wheel over the map zooms in on scroll up and out on scroll down; outside the map, normal page scrolling remains. `Import` reports places via optional `onPlacesChange`; `pages/Trip.tsx` composes map, legs, import, bookings, expenses.
- Transport: ORS if `ORS_API_KEY` set, else keyless OSRM demo (driving; walk/cycle estimated), then straight-line fallback (all marked approximate); transit derived from drive and marked approximate; rule-based recommendation; costs are rough USD constants; `route_cache` table.
- Best routes: select 2–8 mapped places and a start; `POST /trips/{trip_id}/route-recommendations` compares every fixed-start order (up to 5,040), using at most 49 directed pair lookups with a 60-second deadline. Up to three results, sorted by driving time, distance, then IDs. Missing legs exclude orders; any fallback flags the whole comparison. No itinerary mutation, live traffic, opening hours or stop times. Cache fill collisions reuse the already-committed edge.
- Selected-route transport: **Show transport for Route N** calls `GET /trips/{trip_id}/legs` with repeated ordered `place_ids` (2–8). Existing mode recommendations now follow that order; driving-only ranking is unchanged. No query means original itinerary order. `Trip` owns the temporary selection; `GettingAround` cancels/ignores superseded requests and resets loading state when the order changes. **Use itinerary order**, changed planner inputs or places reset selection.
- Bookings: text and PDF (pypdf) only. **Images rejected with 415** (no OCR/vision); gap vs spec. Manual edit sets confidence to 1.0.
- Expenses: booking costs merged at read time; static rates in `backend/app/data/fx_rates.json` (per USD, illustrative); unknown currencies excluded and flagged. Money is float, rounded at output.
- All tables user-scoped (`DEFAULT_USER_ID`), except `geocode_cache` and `route_cache`. Migrations 0001-0006.
- `evals/` lives in `backend/evals/` (spec says `trip-hub/evals/`).

## Verified vs not verified
- Latest checks: frontend 31 tests passed, lint/build clean; backend 143 passed, 1 skipped, ruff/format/mypy clean. Existing Starlette/httpx deprecation warning remains. Tests include ordered transport, ownership/selection validation, deadline, rapid route switching, late responses, retry, planner reset and place removal, alongside earlier ranking/cache coverage.
- Selected-route browser check: real React -> isolated FastAPI/in-memory data/fake router; selected stop order and walking/cycling recommendations, delayed Route 1 followed by Route 2, error/retry, original itinerary restoration, unchanged place records, named controls and 320/768/1024/1440 layouts all passed. Temporary server/browser helpers were stopped and removed.
- Route UI: isolated Chrome -> real FastAPI with in-memory test data/fake routing verified five-place selection, 24-order top three, fallback/empty/error/retry states, unchanged itinerary, named controls and widths 320/768/1024/1440 without page overflow. A separate live OSRM smoke on five public Paris landmarks returned 24 feasible orders and three results without fallback (fastest 2,333 s / 14,190.8 m). No user database mutations during verification.
- UI verified in isolated Chrome using synthetic API responses: map/tiles, booking and expense displays, 320/768/1024/1440 widths without page overflow, named controls and keyboard skip navigation; no console errors/warnings. Not a full live-data product walkthrough or accessibility certification.
- Live baseline: 15 itineraries / 30 sources; extraction F1 0.972, geocode 0.868, merge F1 0.915, schema validity 1.000. See `backend/evals/results/qwen2.5_7b-instruct.md`. Rerun reused caches; 1801.6s is summed uncached LLM latency, not a cold-run benchmark.
- Risks: Nishiki Market and West Lake were confidently geocoded thousands of kilometres away. Some extraction errors reflect incomplete gold labels; coordinates still need spot-checking. Do not equate aggregate target attainment with production readiness.
- Not verified: full real-data workflow, live ORS, Postgres, Docker Compose, cascade deletes on Postgres. Docker is not installed. Expenses section does not refresh when a booking is added until reload.

## Commands
- Backend (from `trip-hub/backend`): `.\.venv\Scripts\pytest -q`, `ruff check . --fix`, `ruff format .`, `mypy .`, `python -m evals.run [--live] [--model M]`.
- Frontend (from `trip-hub/frontend`): `npm test`, `npm run lint`, `npm run build`.
- The API on 8000 was restarted to load selected-route transport (`DATABASE_URL=sqlite:///./dev.db`); frontend on 5173 was left running. API runs as detached shell `trip-hub-api`, without auto-reload. Health and the OpenAPI `place_ids` parameter were verified. Refresh, open a trip, generate **Best routes**, then choose **Show transport for Route N**. Full live import/bookings flow remains unverified. Native setup: backend with `DATABASE_URL=sqlite:///./dev.db`, `alembic upgrade head`, `uvicorn app.main:app`; frontend `npm run dev`.

## Gotchas
- Windows PowerShell 5.1. `create` tool fails if the file exists (use `edit`). `Stop-Process` is blocked: run servers async and use `stop_powershell`.
- Don't import one test module from another (mypy duplicate names). React tests need `cleanup()`; match text with `/^Name/`.
- Ruff: B008 needs `Annotated[..., Depends()]`; ISC004 rejects implicit string concat. oxlint: no setState synchronously in effects; only export components from component files.
- SQLAlchemy: a column named `date` shadows the `date` type in annotations; use `import datetime as dt`.
- Git: `git add trip-hub docs/intent`. Commit trailer `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>`.

## Next steps
1. User review of route selection and Getting around with five familiar places; then review the baseline's wrong-location matches and label gaps. Keep the Pipeline checkpoint open until human review.
2. "Features" checkpoint: full-flow review with the user (see commands above); optionally write a seed script (overlaps Task 13) so the map, legs and totals can be checked without an LLM.
3. Task 13 seed data and runs page, Task 14 README/CI/demo.

## Rules
- Follow `C:\Users\bengchee\AI_learning\ideas\.github\copilot-instructions.md`: run `project-journal` after every task (journal in `docs/JOURNAL.md`, update the Summary table, mark the todo).
- Don't invent results; write "Not yet verified" where true.
