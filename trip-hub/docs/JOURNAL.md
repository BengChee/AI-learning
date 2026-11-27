# Project Journal

## Summary
| Date | Title | Key decision |
|---|---|---|
| 2026-11-27 | Task 1: Project scaffold and Docker Compose | FastAPI + React (Vite/TS) + Postgres in Docker Compose |
| 2026-11-27 | Task 2: Trips CRUD, API and UI | User-scoped trips table; SQLite in-memory for API tests, Vitest + mocked fetch for UI |

---

## [2026-11-27] Task 1: Project scaffold and Docker Compose

**What was done:** Created the `trip-hub/` skeleton: FastAPI backend with `/health` and a pytest test, Vite React TypeScript frontend that shows the API status, Dockerfiles for both, `docker-compose.yml` (db, api, web), `.env.example`, `.gitignore` and a `Makefile`.

**Why (problem / goal):** Every later slice (trips, AI pipeline, map) needs a runnable base. The goal is a one-command start (`docker compose up --build`) so an interviewer can run the project.

**Expected output:** `docker compose up --build` starts Postgres, API and web; `GET /health` returns 200; the web page shows "API status: ok".

**Actual outcome:** Verified natively, not through Docker: backend `pytest` 1 passed, `ruff check`, `ruff format --check` and `mypy` clean; frontend `npm run lint` and `npm run build` pass; a live `curl localhost:8000/health` returned `{"status":"ok"}`. Docker Compose itself: Not yet verified (Docker is not installed on this machine).

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| All TypeScript (Node backend + React) | One language | Weaker Python AI/eval tooling; less signal for AI-engineering roles |
| Flask or Django instead of FastAPI | Familiar, mature | No native Pydantic schemas or async; more setup for typed APIs |
| SQLite instead of Postgres | No extra service | Weaker fit for multi-user later; less realistic deployment story |

**Why this path:** FastAPI gives typed request/response models through Pydantic, which the LLM structured-output pipeline reuses. React suits a UI made of independent data-driven pieces. Postgres and Compose match the "easy to run, realistic deployment" constraint and the planned multi-user growth.

**Trade-offs / risks:** Docker setup is unverified until Docker is installed. The Vite dev server runs inside the web container, which is fine for a demo but not a production build.

**Evidence:** `trip-hub/backend/tests/test_health.py` passes; frontend production build output `dist/` (219 kB JS, 68.6 kB gzip); files under `trip-hub/`.

**AI concepts demonstrated:** None yet (infrastructure only). Foundation for structured output: validating data against a schema, in this case Pydantic.

**Interview talking point:** "I set up the project so anyone can run it with one command, and chose FastAPI because its Pydantic models double as the schemas I validate LLM output against."

**Likely follow-up questions:**
1. Why FastAPI over Flask? - Built-in Pydantic validation and automatic API docs; the same models validate LLM output.
2. Why Docker Compose? - Reproducible environment for interviewers; API, web and database start together.
3. What would you do differently for production? - Build a static frontend served by a web server, run migrations on deploy, add auth and secrets management.

**Next steps:** Install Docker and verify `docker compose up --build`; Task 2: trips CRUD vertical slice.

---

## [2026-11-27] Task 2: Trips CRUD, API and UI

**What was done:** Added a `trips` table (SQLAlchemy model + Alembic migration `0001`), Pydantic schemas with validation, `POST/GET/DELETE /trips` endpoints, and a React `Trips` page (list, add form, delete) with a typed API client. Added Vitest + Testing Library on the frontend and an in-memory SQLite fixture for API tests.

**Why (problem / goal):** First vertical slice through database, API and UI, proving the stack end to end before the AI pipeline. Every later feature (places, bookings, expenses) hangs off a trip.

**Expected output:** Create, list and delete trips from the browser; invalid input (end date before start, non-uppercase or non-3-letter currency) is rejected with HTTP 422; every row carries `user_id`.

**Actual outcome:** Backend: 5 pytest tests pass; ruff, ruff format and mypy clean; Alembic upgrade and downgrade succeed on SQLite. Frontend: 3 Vitest tests pass; lint and build clean. A live run against the migrated API returned 201 on create, correct CORS header for `http://localhost:5173`, list, 204 on delete and an empty list afterwards. Not yet verified: Postgres (Docker not installed) and a manual click-through in the browser.

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Test against Postgres only | Identical to production | Needs Docker for every test run; slower feedback |
| Skip Alembic, use `create_all` | Less code | No migration history; harder schema changes later |
| Global state library (Redux) for the UI | Scales to big apps | Overkill now; `useState` is enough and easier to learn |

**Why this path:** SQLite in memory keeps the API tests fast and runnable anywhere, with Postgres still the real target via Compose. Alembic from the start makes later schema changes (places, bookings) safe. Plain React state keeps the first UI slice easy to understand while learning React.

**Trade-offs / risks:** SQLite and Postgres differ (for example SQLite drops timezone info on `created_at`), so Postgres behavior is unverified until Docker is available. The single hard-coded `DEFAULT_USER_ID` is a placeholder for real auth.

**Evidence:** `trip-hub/backend/tests/test_trips.py` (4 tests), `trip-hub/frontend/src/pages/Trips.test.tsx` (3 tests), `trip-hub/backend/alembic/versions/0001_create_trips.py`.

**AI concepts demonstrated:** None yet. Schema validation with Pydantic (rejecting invalid data at the boundary) is the same mechanism later used to validate LLM structured output.

**Interview talking point:** "Every table is user-scoped from day one, so adding multi-user later is an auth change, not a data migration."

**Likely follow-up questions:**
1. Why test with SQLite if you deploy on Postgres? - Fast, dependency-free unit/API tests; integration against Postgres runs in Compose and CI.
2. Why Alembic? - Versioned, reversible schema changes; needed as places, bookings and expenses are added.
3. How would you add multi-user? - Add auth to derive `user_id` per request and replace the constant; queries are already filtered by it.

**Next steps:** Task 3: provider interfaces and the GitHub Models LLM client; verify Postgres once Docker is installed.
