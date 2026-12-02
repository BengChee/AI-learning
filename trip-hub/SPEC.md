# Spec: Trip Hub — V1.2

Intent: `docs/intent/trip-hub.md`

## Objective

Build a trip-planning hub that turns messy, pasted itineraries (several sources, any format) into one clean, deduplicated, geocoded set of places, then shows them on a map with recommended transport between stops. Bookings and expenses live in the same app.

**User:** the author (single user in v1; schema is user-scoped so multi-user can be added later).
**Purpose:** interview portfolio piece demonstrating applied AI engineering depth: structured extraction, entity resolution, tool/API orchestration, evals, and reproducible deployment.

### User stories

1. As a traveler, I create a trip and paste 1..N raw itineraries; I get one merged place list grouped by day.
2. As a traveler, I see places on a map and, for consecutive stops, the recommended transport mode, duration and cost.
3. As a traveler, I paste or upload a booking confirmation (flight/hotel) and see it as structured data on the trip timeline.
4. As a traveler, I see expected expenses (manual entries plus booking costs) totaled by category and currency.
5. As an interviewer, I run one command and explore the app with seeded sample data, and read eval results in the README.

## Assumptions (please correct)

1. Web app: Python FastAPI backend, React (Vite + TypeScript) frontend, PostgreSQL, all in Docker Compose.
2. LLM provider: any OpenAI-compatible chat endpoint behind a thin provider interface. Default is a local Ollama (free, no key, runs in Docker Compose under the `llm` profile). Hosted providers (Gemini, OpenAI, Azure) work by changing `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY`. GitHub Models was retired on 2026-07-30, so it is not used. Structured output is requested as a JSON object, validated against the Pydantic schema, and retried with the validation error on failure.
3. Geocoding: Nominatim (OpenStreetMap), about 1 req/s with a User-Agent header, results cached in the DB; provider interface allows Google Places later.
4. Routing: OpenRouteService (free key) for driving/walking/cycling; public transit is best-effort and may be LLM-summarized from route data, flagged as approximate.
5. Map: Leaflet + OpenStreetMap tiles (no paid key).
6. Booking upload is text paste or PDF/image; images go through a vision-capable model.
7. Currency conversion uses a static rates file in v1 (no live FX).

## Core AI Pipeline (the centerpiece)

```
raw text(s) -> [1 extract] -> candidate places (per source)
            -> [2 normalize] -> canonical name, city, country, day, notes, confidence
            -> [3 geocode]  -> lat/lng + provider id, ambiguity candidates
            -> [4 merge]    -> deduplicated places, conflicts surfaced
            -> persisted Trip itinerary
```

- **Extract:** LLM structured output (strict schema), per-source, retries with validation errors fed back.
- **Normalize/disambiguate:** use trip context (country, neighboring stops) to resolve ambiguous names ("Springfield", "Central Station").
- **Geocode:** tool call to geocoder; low-confidence or multi-candidate results are flagged, not silently chosen.
- **Merge:** dedupe across sources using geo distance + name similarity + LLM adjudication for borderline pairs; keep provenance (which source mentioned it) and surface conflicts (e.g. different days).
- **Observability:** each run stores prompts, model, token usage, latency, cost, and per-stage outputs for debugging and the README.

## Evals

- **Dataset:** `evals/data/` with 15-25 hand-labeled itineraries (varied formats: bullet lists, prose, tables, multi-language, typos) and gold place lists with coordinates.
- **Metrics:** extraction precision/recall/F1 on places; geocode accuracy (within 500 m of gold); merge dedupe precision/recall (pairwise); schema-validity rate; cost and latency per itinerary.
- **Runner:** `make eval` produces a Markdown report committed to `evals/results/` and summarized in the README. Supports comparing two models/prompts.
- Evals run against recorded fixtures by default (deterministic, no key); `--live` calls the real APIs.

## Features (V1)

| Area | Behavior |
|---|---|
| Trips | Create/list/delete trips (name, country/region, date range, home currency) |
| Itinerary import | Paste N sources, run pipeline, review/edit results, resolve flagged ambiguities, save |
| Map | Leaflet map with markers by day, click for details, ambiguity markers highlighted |
| Transport | For consecutive stops in the itinerary or a selected recommended route: mode options with duration, distance, est. cost; one recommended with a short rationale. Refresh on route selection without saving a reorder |
| Route recommendations | Select 2–8 mapped places and a starting place; compare every visit order and show up to three fastest estimated driving routes with distance/time. No itinerary changes; details in `SPEC-route-recommendations.md` |
| Bookings | Paste/upload confirmation; extract type, provider, dates, locations, confirmation code, cost; show on timeline |
| Expenses | Manual entries + auto-linked booking costs; totals by category/day/currency; converted to home currency |
| Seed data | Sample trip with itineraries and bookings loaded on first start |

## Tech Stack

- Backend: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 + Alembic, httpx, pytest
- Frontend: React 18, Vite, TypeScript, Leaflet, Vitest + Testing Library
- DB: PostgreSQL 16
- Infra: Docker Compose (api, web, db)
- Lint/format: ruff, mypy (backend); eslint, prettier (frontend)

## Commands

```
Run all:        docker compose up --build
Backend tests:  docker compose run --rm api pytest -q
Backend lint:   docker compose run --rm api sh -c "ruff check . && ruff format --check . && mypy ."
Frontend tests: docker compose run --rm web npm test
Frontend lint:  docker compose run --rm web npm run lint
Migrations:     docker compose run --rm api alembic upgrade head
Evals (oracle check): make eval
Evals (live):     make eval ARGS="--live"
```

## Project Structure

```
trip-hub/
  SPEC.md
  docker-compose.yml
  Makefile
  .env.example          -> API keys and settings (never commit .env)
  backend/
    app/
      api/              -> FastAPI routers (trips, import, bookings, expenses)
      pipeline/         -> extract, normalize, geocode, merge stages
      providers/        -> llm, geocoder, router interfaces + implementations
      models/           -> SQLAlchemy models (all user-scoped)
      schemas/          -> Pydantic schemas
    tests/
    alembic/
  frontend/
    src/{components,pages,api,lib}
  evals/
    data/               -> labeled itineraries + gold
    fixtures/           -> recorded provider responses
    results/            -> committed reports
  docs/                 -> architecture diagram, decisions
```

## Code Style

Typed, small functions, providers behind interfaces, structured output validated by Pydantic:

```python
class PlaceCandidate(BaseModel):
    name: str
    city: str | None = None
    country: str | None = None
    day: int | None = Field(default=None, ge=1)
    notes: str | None = None
    confidence: float = Field(ge=0, le=1)

async def extract_places(source: str, llm: LLMProvider) -> list[PlaceCandidate]:
    return await llm.structured(EXTRACT_PROMPT, source, schema=list[PlaceCandidate])
```

Conventions: snake_case Python, PascalCase React components, no business logic in routers, no direct SDK calls outside `providers/`.

## Testing Strategy

- **Unit (pytest):** each pipeline stage with fake providers; merge logic with property-style cases; expense math and currency conversion.
- **Integration:** API + Postgres via compose; full import flow using recorded fixtures.
- **Frontend (Vitest):** import flow, ambiguity resolution, expense totals rendering.
- **Evals:** as above; CI fails if F1 drops more than a set threshold from the committed baseline.
- **E2E smoke:** `docker compose up` then seeded trip loads and map renders (scripted check).
- Live API tests are opt-in only (marked, skipped by default).

## Boundaries

- **Always:** validate LLM output against schemas; flag ambiguity rather than guessing; keep provider calls behind interfaces; scope every row by `user_id`; run tests and lint before commit; log per-run cost/latency.
- **Ask first:** adding paid services or new dependencies; DB schema changes after the first migration; changing the eval dataset's gold labels; changing CI config.
- **Never:** commit API keys or `.env`; send personal booking data to services beyond the configured providers; delete or weaken failing evals/tests to pass; hit live APIs from default test runs.

## Success Criteria

Implementation note (2026-12-01): the shipped frontend uses React 19 and oxlint,
not the original React 18/eslint/prettier tooling proposal. Update
(2026-12-02, issues #1-#9): runs now store full prompts, replies and per-stage
outputs (extract, geocode, merge), and re-imports match saved places (the saved
place wins; borderline pairs adjudicated; day conflicts flagged). A live re-import
into a copy of the sample trip added no duplicates. Remaining limits: real-model
adjudication quality on saved pairs is not measured by the eval, and saved places
have no city/country context. Native and isolated-browser evidence is documented in
`docs/JOURNAL.md`; Docker/hosted CI, live vision and human sign-off remain open.

1. `docker compose up --build` on a clean machine with only `.env` keys starts all services and serves a seeded sample trip.
2. Pasting 3 messy itineraries for the sample trip yields one merged list with no duplicate places and flagged ambiguities.
3. Eval report committed with targets: extraction F1 ≥ 0.85, geocode accuracy ≥ 0.85 (within 500 m), merge pairwise F1 ≥ 0.85, schema-valid output ≥ 98%.
4. Map shows all geocoded places; each consecutive pair shows a recommended transport with rationale.
5. A pasted flight and hotel confirmation appear as structured bookings and their costs flow into expenses.
6. Expense tab totals match manual calculation on the seed trip (unit-tested).
7. README includes architecture diagram, eval results table, cost-per-import figure, and a link to the demo video.
8. All tests and lint pass in Docker; no secrets in the repo.

## Out of Scope (Deferred)

- Email inbox sync for bookings: needs OAuth and privacy handling.
- Live flight tracking: external dependency, little AI value.
- Auth and multi-user: schema is user-scoped now; auth deferred.
- In-app booking: out of purpose.
- Live FX rates: static rates are enough for v1.
- Full public-transit routing: best-effort only.
- Mobile app / offline mode.

## Open Questions

Resolved: LLM is a local Ollama behind an OpenAI-compatible interface (GitHub Models is retired); services are Nominatim and OpenRouteService; eval targets accepted; project lives in `trip-hub/` in this repo; Python backend + React frontend confirmed.

1. Which Ollama model gives acceptable extraction quality on your hardware? Default `qwen2.5:7b-instruct`; decide from the Task 7 baseline eval.
