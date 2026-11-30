# Trip Hub: Session Handoff

Updated: 2026-12-01. Read this, then [todo](../tasks/todo.md), [plan](../tasks/plan.md), [spec](../SPEC.md), [README](../README.md) and [journal](JOURNAL.md).

## Goal
Local travel-planning showcase: merge messy itineraries, review locations, map stops, compare routes, manage bookings/expenses and inspect model usage. FastAPI + React/TypeScript; Compose PostgreSQL or native SQLite.

## Current state
- Tasks 1-14 implementation deliverables are present. Complete/release checkpoints remain open; see explicit gates and original-spec gaps in `tasks/todo.md`.
- Completion work includes guarded geocoding, one-time Paris sample, paginated run history/cost estimates, validated opt-in booking images, immediate expense refresh, recorded eval gate, CI, browser smoke, README/architecture and `docs/demo.webm`.
- Latest code/test checkpoint: `c8650bc` (SQLite integrity safeguards), following `efd7379` and browser fix `1ff5fc2`. Documentation follows it; use Git for the current HEAD and working-tree state.
- User explicitly authorized committing and pushing this session's changes and accumulated local commits to existing `origin/master` on 2026-12-01, correcting an initial `origin/main` request. Do not create or push `main`.
- Publication authorization is not release sign-off. Check `git status`, the remote branch SHA and hosted Actions for publication/CI status rather than inferring it from local checks.
- Last verified runtime: API 8000 (detached `trip-hub-api-0009`), UI 5173, existing Ollama 11434 (`trip-hub-ollama`). API restarted with current code and migration 0009; health and sample endpoints passed. Recheck availability after a session restart.
- `backend/dev.db` was consistently backed up before migration; every old trip/place/run/booking/expense value was preserved. Private backup: session `a8e77e26-5cf0-4d3d-a5a2-bd2db6f559f7`, `files\trip-hub-dev-before-0008.db`; never commit it.
- Partial human review completed: the user passed the sample itinerary/map/layout, route ranking/selection/reset, and booking/budget presentation. Full gold/location review and release sign-off remain open. The video could not be played and the user chose to skip it; do not record a video pass.
- The sample was initially absent: the live API listed no trips and the native initialization marker already existed. With explicit user approval, added `Paris weekend (sample)` as trip 2; live API confirms exactly five Paris stops, two bookings and EUR 690.
- Review preparation exposed orphan child rows and reused trip IDs. The root cause is now fixed: application SQLite connections enable foreign keys; migration 0009 adds non-reusing trip IDs and reserves all orphan-referenced IDs. All eight application tables and 11 legacy orphan rows were preserved. Orphan recovery remains open; do not delete or reattach those rows automatically.
- Private pre-review backup: session `676515a4-be24-4286-a122-81c0e148a00a`, `files\trip-hub-dev-before-human-review.db`. Backup integrity passed; never commit it.
- Private pre-0009 backup: the same session, `files\trip-hub-dev-before-0009.db`. Rehearsal and live migration matched every existing application row and the original foreign-key violations; integrity passed. Rehearsal/mutation scratch files were removed.

## Decisions made
- User approved CI/dependencies and additive seed/cost migrations. Do not install machine-wide tools or download models. A session-local video encoder was explicitly approved.
- Installed runtime model: `qwen2.5:7b-instruct`, OpenAI-compatible `http://localhost:11434/v1`; separate from the CLI assistant model.
- `LLM_TIMEOUT_SECONDS` defaults to 120; native app explicitly uses 600 after real local requests exceeded two minutes. This is per-request, not an import deadline.
- One-time seed preserves existing trips and does not recreate a deleted sample. Five Paris stops, fictional bookings and EUR 690 total; no fabricated model run.
- Costs use explicitly configured token prices; unknown historical/failed-source usage stays null. Native API uses zero Ollama API rates; hardware costs are not measured.
- Images: validated single-frame PNG/JPEG/WebP, 5 MB input/output, 20 megapixels, metadata stripped, uncached vision. Requires `LLM_VISION_MODEL`; scanned PDFs still need text or conversion.
- Routes: 2-8 mapped stops, fixed start/open finish, exhaustively rank up to 5,040 orders. Choosing a route refreshes transport but never persists an itinerary reorder. Existing mode/estimate labels remain.
- Imports dedupe within one batch and append to existing saved places. Run history is metadata, not full stored prompts/per-stage traces; both original-spec gaps remain explicit.
- Default-user scoping is not authentication. Use synthetic data; text responses can remain in the local model cache after deleting a trip.
- The user accepts the disclosed evaluation limitations for the local demo only. No gold-label edits were authorized. Video review is deferred, not approved.
- User explicitly approved the SQLite schema safeguard, backed-up local migration and API restart, with all orphan records preserved. No schema approval extends to the separate import/trace gaps.

## Verified vs not verified
- Backend after integrity fix: 175 passed, 3 opt-in skips; ruff/format/mypy clean. Isolated Chrome workflow passed with enforced foreign keys. Previous unchanged frontend baseline: 34 passed, lint/build clean, npm audit zero findings. Existing Starlette/httpx deprecation warning remains.
- Integrity regressions failed before the fix. Coverage includes scoped cascades, stale-place inheritance, non-reused IDs, native new connections, preservation of legacy rows with/without live trips, downgrade/re-upgrade, and rollback after an injected table-drop failure. Inverted enforcement guard failed its test; source restoration was hash-verified. Direct code review found no remaining significant issue.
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
- Keep SQLite FK listeners engine-scoped. Alembic uses a separate FK-off connection for parent-table copies, inside explicit `BEGIN IMMEDIATE`; a global listener could cascade-delete children during a rebuild. Downgrade below 0009 removes non-reuse protection.
- Temporary test servers were stopped. The clean-checkout copy, downloaded session-local tools and mutation scratch file were removed; scan reports, screenshots and the private database backup remain.

## Next steps
1. Native orphan prevention/ID reuse is fixed and deployed locally. Existing orphan recovery is deferred by the user's preservation decision. Full gold/location review, video playback review and release sign-off remain open.
2. Address the tracked stored-trace and existing-place dedupe gaps with explicit data-retention/import semantics before claiming every original success criterion.
3. Verify the authorized `origin/master` publication and inspect hosted CI/Compose results. Required branch checks still need configuration; live vision requires a separately approved installed model.

## Rules to follow
Follow `C:\Users\bengchee\AI_learning\ideas\.github\copilot-instructions.md`: incremental implementation, failing regression first, debugging on failures, code review before checkpoints, security before publishing and project-journal after meaningful tasks. Completed work is already journaled. Preserve user data, use the Copilot co-author trailer and report unverified gates plainly.

Repository-only journaling convention: include **Skills used** in every new journal
entry, naming skills actually invoked or applied. Distinguish newly invoked skills
from previously loaded skills reused for the task; never infer unverified historical
usage. This session's human-review and SQLite-integrity entries have been backfilled.
