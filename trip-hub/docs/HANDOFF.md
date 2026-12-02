# Trip Hub: Session Handoff

Updated: 2026-12-02. Read [todo](../tasks/todo.md), [plan](../tasks/plan.md), [spec](../SPEC.md), [README](../README.md) and [journal](JOURNAL.md) after this.

## Goal
Local travel-planning showcase: merge itineraries, review/map places, compare routes, manage bookings/expenses and inspect model usage. FastAPI + React/TypeScript; Compose PostgreSQL or native SQLite.

## Current state
- Tasks 1-14 deliverables exist; original-spec gaps and release gates remain in todo.
- `master` HEAD and remote `origin/master` both verified at `3a852c1`; SQLite fix is `c8650bc`. The earlier 22 local commits were also pushed. Do not create/push `main`.
- Spec-gap work is tracked in GitHub issue #1 (tickets #2-#9). #2, #6 and #3 pushed (`45e5cad`; #3 = obvious saved-place duplicates join the saved place, "Already in trip" label). #7 pushed (`b9d7923`). #8 pushed (`55178f3`). #4 pushed (`7a505c0`). #5 pushed (`7383b0b`). #9 verified (live re-import on a copy of dev.db; regression test added). Both original-spec gaps are closed; parent #1 left open for the user.
- Native DB is at migration 0011 (run place counts; backups `trip-hub-dev-before-0010.db` and `trip-hub-dev-before-0011.db` in session `32f295dc-75fa-4647-928d-04588e3e6c44` files). Migration 0009 added: application FK enforcement, atomic migrations and non-reused trip IDs. All eight application tables and 11 legacy orphan rows were preserved; do not delete or reattach orphans.
- Approved sample is trip 2: five Paris stops, two fictional bookings, EUR 690. Human itinerary/map/layout, routes/transport reset and budget review passed.
- Last verified runtime: API 8000 (`trip-hub-api-0010`, restarted 2026-12-02), UI 5173, Ollama 11434. Availability was not rechecked during compaction.

## Decisions made
- Local model: `qwen2.5:7b-instruct` at `http://localhost:11434/v1`; native request timeout 600 seconds (default 120). No machine-wide tools or additional model downloads.
- Seed runs once, preserves existing trips and never recreates a deleted sample. No fabricated model run.
- Costs use explicit token prices; unknown usage stays null. Native Ollama rates are zero; hardware/electricity costs are not measured.
- Images are validated, metadata-stripped and uncached; require `LLM_VISION_MODEL`. Routes use 2-8 stops, fixed start/open finish; route selection never saves an itinerary reorder.
- Approved re-import semantics: saved place wins (ID, name, location, status, user resolution kept); provenance appended; differing days flag a conflict (#4). Traces store full prompts/replies, on by default (`STORE_RUN_TRACES`), deleted with run/trip plus manual per-run delete (#8), no automatic limit.
- User accepts disclosed eval limitations only for a local demo. Gold labels remain unchanged; video review was skipped because playback failed, not passed.
- Publication was explicitly authorized to `origin/master`; this was not release sign-off or approval for orphan recovery.

## Verified vs not verified
- Local backend: 175 passed / 3 opt-in skips; ruff/format/mypy clean. Frontend baseline: 34 passed, lint/build clean, audit zero findings. Isolated Chrome workflow passed.
- [Hosted CI 46483495432](https://github.com/BengChee/AI-learning/actions/runs/46483495432) at `3a852c1`: backend, frontend, Compose/PostgreSQL and secrets jobs all succeeded. Container seed/cascade smoke and quality checks passed; Docker remains unavailable locally.
- Recorded eval: extraction .972, geocode .868, merge .915, schema 1.000; original targets/no-drop gate passed. Real-provider API flow passed in 538.38 seconds; details in journal.
- SQLite regression-first checks, legacy-row preservation, downgrade/re-upgrade, injected-failure rollback and mutation checks passed. Native migration was backed up/rehearsed; sample remained intact.
- Full-history/staged Gitleaks scans passed. Not yet verified: branch protection, live vision, full human gold/location review, video playback and release sign-off.

## Commands
- Backend (`trip-hub\backend`): `.\.venv\Scripts\pytest -q`; `.\.venv\Scripts\ruff check .`; `.\.venv\Scripts\ruff format --check .`; `.\.venv\Scripts\mypy .`; `.\.venv\Scripts\python -m evals.run --recorded --check`.
- Frontend (`trip-hub\frontend`): `npm test`; `npm run lint`; `npm run build`; `npm run dev`. For `npm run test:e2e`, set `TRIPHUB_PYTHON` to backend venv Python; installed Chrome and free ports 8011/5181 required.
- Native backend: `$env:DATABASE_URL = "sqlite:///./dev.db"`; use venv `alembic upgrade head`, `python -m app.seed`, `python -m uvicorn app.main:app`. Stop API/back up before upgrades; full environment commands are in README.

## Gotchas
- Never commit `.env`, databases/backups, caches, browser outputs or personal confirmations. Private pre-review/pre-0009 backups are in session `676515a4-be24-4286-a122-81c0e148a00a` files; exact names are in journal.
- Native config reads `backend\.env`, not parent `.env`; restart the non-reloading API after code/config changes. Default-user scoping is not authentication; use synthetic data.
- SQLite FK hooks must be engine-scoped. Alembic needs separate FK-off connections and explicit `BEGIN IMMEDIATE` for safe parent-table copies. Downgrading below 0009 removes ID-reuse protection.
- Keep default tests/replay offline; oracle eval is plumbing, not model quality. Never change gold labels or weaken gates to pass. Text cache can outlive trip deletion.
- Existing Starlette/httpx deprecation warning remains. Session-local scanners/rehearsal/mutation scratch files were removed; private backups/reports remain.

## Next steps
1. Review and close parent issue #1 if satisfied (agents must not close parents). Optional: add saved-pair cases to the eval (gold-label changes need approval).
2. Address branch protection and remaining human/live-vision gates separately. Keep legacy orphan recovery deferred unless explicitly authorized.

## Rules to follow
- Follow `..\ideas\.github\copilot-instructions.md` (relative to repo root): incremental implementation, regression first, debugging on failures, review before checkpoints, security before publication, and journal after meaningful tasks.
- Every repository journal entry needs **Skills used**, distinguishing invoked vs reused skills; never infer old usage. `project-journal` is unavailable in the installed registry; use the existing journal format manually.
- Preserve user data; ask before schema/dependency/CI/gold-label changes. Do not infer new commit/push approval; authorized commits include the Copilot co-author trailer.
