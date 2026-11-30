# Implementation Plan: Trip Hub V1

Source spec: `trip-hub/SPEC.md`
Task list: `trip-hub/tasks/todo.md`

## Overview

Build the Trip Hub in vertical slices so each task ends with something runnable. The AI pipeline and its evals come early because they carry the project's interview value and the highest technical risk. UI, bookings, transport and expenses follow. Each React task includes a short "why" note, since the frontend is new to the author.

## Architecture Decisions

- **Python (FastAPI) + React (Vite, TypeScript):** Python for the AI pipeline and eval tooling; React for a UI made of independent, data-driven pieces.
- **Provider interfaces (`LLMProvider`, `Geocoder`, `Router`):** isolate external APIs so tests use fakes and evals use recorded fixtures.
- **Fixtures by default:** tests and evals replay recorded provider responses, so they are deterministic, free and runnable without keys. `--live` is opt-in.
- **Pipeline stages as pure-ish functions:** extract, normalize, geocode, merge each take and return Pydantic models, so each can be unit-tested and evaluated alone.
- **User-scoped data from day one:** every table has `user_id`, with a fixed default user in v1, so multi-user is a later addition.
- **Geocode cache in Postgres:** respects Nominatim's rate limit and makes reruns cheap.
- **Run records (target):** each pipeline run stores prompts, model, tokens, latency, cost and per-stage outputs. Current implementation stores metadata/usage/cost; full prompts and stage traces remain an explicit gap in `todo.md`.

## Task List (see `tasks/todo.md` for full acceptance criteria)

### Phase 1: Foundation
- Task 1: Project scaffold and Docker Compose
- Task 2: Trips CRUD, API and UI (first vertical slice)

### Checkpoint: Foundation

### Phase 2: AI pipeline (centerpiece)
- Task 3: Provider interfaces and OpenAI-compatible LLM client (Ollama default)
- Task 4: Extract stage with structured output
- Task 5: Geocode stage with cache and ambiguity flags
- Task 6: Merge and dedupe stage
- Task 7: Eval harness, labeled dataset and baseline report

### Checkpoint: Pipeline

### Phase 3: Product features
- Task 8: Import flow API and review UI
- Task 9: Map view
- Task 10: Transport recommendations
- Task 11: Booking parsing
- Task 12: Expenses tab
- Follow-up (approved 2026-11-30): top-three driving route recommendations.
  See `SPEC-route-recommendations.md`; backend ranking/API precedes the React
  selection/results UI, followed by deterministic and isolated-browser verification.

### Checkpoint: Features

### Phase 4: Showcase
- Task 13: Seed data and run records view
- Task 14: README, architecture diagram, CI, demo video

### Checkpoint: Complete

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Local model too slow or weak at JSON | Med | Schema validation + retry-with-feedback; cache LLM calls by prompt hash; fixtures by default; model is config, hosted providers swappable |
| Nominatim rate limit and ambiguity | Med | DB cache, 1 req/s limiter, flag multi-candidate results instead of guessing |
| Default Ollama model unsuitable | Med | Provider interface; model name is config; compare models in the Task 7 eval |
| Transit data unavailable | Low | Labeled best-effort in v1 (deferred in spec) |
| React learning curve slows UI tasks | Med | Small components, one concept per task, "why" notes |
| Eval targets (F1 ≥ 0.85) not reached | Med | Iterate prompts and merge heuristics; report honest numbers and error analysis |
| Secrets committed by accident | High | `.env` gitignored, `.env.example` only, secret scan in CI |

## Open Questions

- `qwen2.5:7b-instruct` met aggregate Task 7 targets and passed the isolated real-provider workflow. Human label/location review and the remaining release gates are tracked in `todo.md`.

## Completion pass (2026-11-30)

The user approved finishing the remaining work, CI/dependency changes and an
additive migration for first-start seeding and recorded cost estimates.
Do not install Docker, machine-wide tools or additional models. Do not edit gold
labels, publish remotely or claim human sign-off.

1. Reproduce and guard wrong-location geocoding; retain uncertain candidates for
   review instead of trusting prominence or a single result.
2. Task 13a: seed synthetic Paris places, source provenance, bookings and expenses
   once, without changing existing data; test restart/deletion behavior and totals.
3. Task 13b: persist honest cost estimates and expose paginated, user-scoped run
   history in the trip workspace; test loading, errors, empty and populated states.
4. Close booking gaps: validated image uploads using an explicitly configured
   vision model; refresh expense totals after booking mutations.
5. Task 14a: offline recorded-fixture eval regression gate, backend/frontend
   checks, secret scan and isolated Compose/Postgres smoke in CI.
6. Task 14b: quickstart, architecture, eval/cost caveats and a reproducible demo;
   verify the complete workflow in an isolated browser/database.

Each slice gets focused tests and applicable lint/types/build checks before its
commit. Finish with full checks and review. Docker execution, live vision and
human checkpoints remain explicitly blocked until their prerequisites are available.
