# Trip Hub: Session Handoff

Updated: 2026-12-01. Read this, then `tasks/todo.md`, `README.md` and `docs/JOURNAL.md`.

## Goal
Local travel-planning showcase: merge messy itineraries, review locations, map stops, compare routes, manage bookings/expenses and inspect model usage. FastAPI + React/TypeScript; Compose PostgreSQL or native SQLite.

## Current state
- Tasks 1-14 implementation deliverables are present. Complete/release checkpoints remain open; see explicit gates and original-spec gaps in `tasks/todo.md`.
- Completion work includes guarded geocoding, one-time Paris sample, paginated run history/cost estimates, validated opt-in booking images, immediate expense refresh, recorded eval gate, CI, browser smoke, README/architecture and `docs/demo.webm`.
- Latest code/test checkpoint: `efd7379` (clean browser fix: `1ff5fc2`); final docs follow it. Use `git log` for HEAD. All completion commits are local, not pushed.
- Publication target previously confirmed: existing `origin/master`, not a new `main`. This pass does not authorize remote publication.
- Normal API is running on 8000 (detached `trip-hub-api`), UI on 5173, existing Ollama on 11434 (`trip-hub-ollama`). API was restarted with current code and migration 0008.
- `backend/dev.db` was backed up using SQLite's backup API before migration. Every pre-existing trip/place/run/booking/expense value was compared and preserved. Backup is private in this session's `files` directory, never in Git.

## Decisions
- User approved CI/dependencies and additive seed/cost migrations. Do not install machine-wide tools or download models. A session-local video encoder was explicitly approved.
- Installed runtime model: `qwen2.5:7b-instruct`, OpenAI-compatible `http://localhost:11434/v1`; separate from the CLI assistant model.
- `LLM_TIMEOUT_SECONDS` defaults to 120; native app explicitly uses 600 after real local requests exceeded two minutes. This is per-request, not an import deadline.
- One-time seed preserves existing trips and does not recreate a deleted sample. Five Paris stops, fictional bookings and EUR 690 total; no fabricated model run.
- Costs use explicitly configured token prices; unknown historical/failed-source usage stays null. Native API uses zero Ollama API rates; hardware costs are not measured.
- Images: validated single-frame PNG/JPEG/WebP, 5 MB input/output, 20 megapixels, metadata stripped, uncached vision. Requires `LLM_VISION_MODEL`; scanned PDFs still need text or conversion.
- Routes: 2-8 mapped stops, fixed start/open finish, exhaustively rank up to 5,040 orders. Choosing a route refreshes transport but never persists an itinerary reorder. Existing mode/estimate labels remain.
- Imports dedupe within one batch and append to existing saved places. Run history is metadata, not full stored prompts/per-stage traces; both original-spec gaps remain explicit.
- Default-user scoping is not authentication. Use synthetic data; text responses can remain in the local model cache after deleting a trip.

## Verified vs not verified
- Backend: 168 passed, 3 opt-in skips; ruff/format/mypy clean. Frontend: 34 passed, lint/build clean, npm audit zero findings. Existing Starlette/httpx deprecation warning remains.
- Recorded replay: extraction F1 .972, geocode .868, merge F1 .915, schema 1.000. Gate requires original targets and no baseline drop. Missing recordings fail closed; gold labels/historical live report unchanged.
- Real-provider API flow passed in 538.38 seconds: three sources, five expected Paris locations within 500 m, 24 orders/top three, selected-route transport, unchanged itinerary, two bookings, EUR 690 and run history.
- Real Chrome flow passed in the main and clean checkout, including six concurrent fixture creates, 320/768/1024/1440 layouts and no console warnings/errors. Fixtures are synthetic; the 9.8-second demo uses live OSM tiles.
- Clean native checkout passed dependency install, migrations, sample seed, API readiness and all backend/frontend gates. A fixture-only shared-connection rollback race was reproduced and fixed with async session serialization; no retries/sleeps hide it.
- Independent code review found no significant issues in the completion pass. A deliberately inverted geocode condition failed its regression; file restoration was hash-verified.
- Actionlint and staged/full-history Gitleaks checks passed. Hosted CI/branch protection, Docker/Postgres, live vision and human release review remain unverified. No machine-wide tools/models were installed.

## Commands
- Backend from `trip-hub\backend`: `.\.venv\Scripts\pytest -q`; `.\.venv\Scripts\ruff check .`; `.\.venv\Scripts\ruff format --check .`; `.\.venv\Scripts\mypy .`; `.\.venv\Scripts\python -m evals.run --recorded --check`.
- Frontend from `trip-hub\frontend`: `npm test`; `npm run lint`; `npm run build`; set `TRIPHUB_PYTHON` to the backend venv Python, then `npm run test:e2e`. Installed Chrome required; test ports 8011/5181 must be free.
- Native API: `DATABASE_URL=sqlite:///./dev.db`, `alembic upgrade head`, `python -m app.seed`, `python -m uvicorn app.main:app`. Use PowerShell env syntax; full commands are in README.
- Opt-in synthetic live flow: `RUN_LIVE_WORKFLOW=1`, `LLM_TIMEOUT_SECONDS=600`, then `pytest -q tests\test_live_workflow.py`.

## Gotchas
- Never commit `.env`, databases, caches, browser outputs or personal confirmations. Notes were previously committed at the user's explicit request.
- Native settings read `backend\.env`, not parent `trip-hub\.env`; restart the non-reloading API after backend/config changes.
- Keep default tests/replay offline. Oracle eval is plumbing, not model-quality evidence. Do not edit gold labels or lower targets to make checks pass.
- Do not import one test module from another. Browser fixture serialization is test-only; PostgreSQL concurrency is not verified by it.

## Next steps
1. Human review of flags/gold labels, itinerary UX and demo; do not mark sign-off automatically.
2. Address the tracked stored-trace and existing-place dedupe gaps with explicit data-retention/import semantics before claiming every original success criterion.
3. After authorization, publish to `origin/master`, inspect hosted CI/Compose results and configure required checks. Live vision requires a separately approved installed model.

## Rules
Follow `C:\Users\bengchee\AI_learning\ideas\.github\copilot-instructions.md`; append the project journal and update its Summary after meaningful tasks. Use focused tests before commits and the Copilot co-author trailer. Preserve user data and report unverified gates plainly.
