# Project Journal

Each new entry includes **Skills used**: name the skills actually invoked or
applied for that task, distinguishing newly invoked skills from previously loaded
skills reused in the session. Do not list skills merely because they were
available or infer unverified historical usage.

## Summary
| Date | Title | Key decision |
|---|---|---|
| 2026-11-27 | Task 1: Project scaffold and Docker Compose | FastAPI + React (Vite/TS) + Postgres in Docker Compose |
| 2026-11-27 | Task 2: Trips CRUD, API and UI | User-scoped trips table; SQLite in-memory for API tests, Vitest + mocked fetch for UI |
| 2026-11-27 | Pivot: GitHub Models retired, use Ollama | Provider-agnostic OpenAI-compatible client, local Ollama default |
| 2026-11-27 | Task 3: Provider interfaces and LLM client | Layered backend: transport, caching, schema validation with retry |
| 2026-11-27 | Task 4: Extract stage | One LLM call per source; place schema with confidence and verbatim mention |
| 2026-11-27 | Task 5: Geocode stage | Deterministic tool call with DB cache; ambiguity flagged, never silently chosen |
| 2026-11-27 | Task 6: Merge and dedupe | Rules decide clear cases; LLM adjudicates only borderline pairs |
| 2026-11-27 | Task 7: Eval harness (partial) | Gold dataset + metrics + oracle plumbing check; live baseline pending |
| 2026-11-27 | Task 8: Import flow API and review UI | Pipeline behind one endpoint; ambiguity resolved by the user; every run recorded |
| 2026-11-27 | Task 9: Map view | react-leaflet CircleMarkers coloured by day; flagged places get a bigger dashed black ring |
| 2026-11-27 | Task 10: Transport recommendations | ORS for drive/walk/cycle, transit estimated and marked approximate; rule-based recommendation |
| 2026-11-27 | Task 11: Booking parsing | One LLM call per confirmation into a typed schema; text and PDF supported, images rejected; edits mark a booking human-checked |
| 2026-11-27 | Task 12: Expenses tab | Booking costs merged with manual expenses at read time; static USD-based rates; unknown currencies excluded and flagged |
| 2026-11-29 | Task 7: Live Qwen baseline | Local Ollama + Nominatim meet aggregate targets; cached rerun, label quality and wrong-location risks documented |
| 2026-11-30 | React UI refresh | Keep React and existing APIs; introduce a consistent travel workspace with responsive layouts and visible review states |
| 2026-11-30 | Map mouse-wheel zoom | Enable Leaflet's existing wheel handler at the user's request; preserve page scrolling outside the map |
| 2026-11-30 | Top-three driving routes | Exhaustively rank 2–8 selected places with a fixed start using cached directed travel times; recommendations do not alter the itinerary |
| 2026-11-30 | Selected-route transport | Keep route selection in UI state and refresh Getting around with validated ordered IDs; ignore superseded requests |
| 2026-11-30 | Geocoding context guard | Flag remote unqualified matches before single-result/prominence selection; include trip region in queries |
| 2026-11-30 | Task 13a: First-start sample | Synthetic Paris trip; durable initialization marker prevents recreation after deletion |
| 2026-11-30 | Task 13b: Run history | Persist configured cost estimates; paginated scoped history with honest unknowns and retries |
| 2026-11-30 | Booking expense refresh | Notify on successful mutations; refresh totals without discarding the expense draft |
| 2026-11-30 | Booking images | Validate and strip metadata before uncached vision calls; explicit missing-model error |
| 2026-12-01 | Pivot: Preserve intercity geocoding | Recorded replay caught an overstrict distance guard; consistent neighbour country preserves legitimate stops |
| 2026-12-01 | Task 14a: Recorded regression gate | Replay actual captured responses without network fallback; require original targets and no baseline drop |
| 2026-12-01 | Pivot: Slow local inference timeout | Keep the 120-second default; allow an explicit finite timeout for slower installed models |
| 2026-12-01 | Task 14b: Browser smoke and demo | Real React/API flow with isolated synthetic providers; production preview avoids the existing Vite dev lock |
| 2026-12-01 | Task 14c: CI and container checks | Pinned read-only Actions, offline quality gates and a separate fresh Compose/PostgreSQL smoke |
| 2026-12-01 | Pivot: Browser fixture transaction isolation | Serialize sessions on the fixture's single SQLite connection; never hide races with retry or slow motion |
| 2026-12-01 | Completion-pass verification and handoff | Native clean checkout and real-provider flow passed; preserve data and keep external/spec gaps explicit |
| 2026-12-01 | Human review and sample preparation | Sample UI walkthrough passed; gold/location and video review deferred; preserve orphan records and track ID-reuse risk |
| 2026-12-01 | Native SQLite integrity safeguards | Enable connection-scoped foreign keys; reserve orphan-referenced trip IDs without changing legacy rows |
| 2026-12-01 | Journal skill tracking | Record actual skill usage per task; repository-only convention |
| 2026-12-01 | Publication preparation | User authorized existing origin/master; separate implementation and documentation commits |
| 2026-12-01 | Publication verification and compact handoff | Remote matches 3a852c1; all hosted CI jobs passed; preserve remaining approval gates |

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

**Next steps:** Task 3: provider interfaces and the LLM client; verify Postgres once Docker is installed.

---

## [2026-11-27] Pivot: GitHub Models retired, use Ollama

**What was done:** While starting Task 3, called the GitHub Models catalog endpoint with the user's `gh` token and got only `OK`. The GitHub docs confirm GitHub Models was fully retired on 2026-07-30. Replaced the planned provider with a local Ollama behind an OpenAI-compatible interface and updated `SPEC.md`, `tasks/plan.md`, `tasks/todo.md` and `.env.example`.

**Why (problem / goal):** The spec assumed a free hosted LLM API with a GitHub token. That service no longer exists, so the plan's default LLM, and its cost and rate-limit assumptions, were invalid. Goal: keep the project free to run and easy for an interviewer to start.

**Expected output:** The same structured-extraction pipeline works against a local model with no API key.

**Actual outcome:** Spec, plan and config updated; the client code is unit-tested. Not yet verified: a real response from Ollama (not installed here) and the quality of the default model.

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Ollama (local, in Docker) | Free, no key, reproducible for interviewers | Needs several GB download and RAM; weaker model quality and speed |
| Google Gemini API free tier | Strong models, OpenAI-compatible endpoint | Needs a key; free-tier limits and terms can change (as GitHub Models showed) |
| OpenAI / Anthropic / Azure paid keys | Best quality | Costs money; interviewers need their own key |

**Why this path:** The user chose Ollama. It keeps "clone and run" free, and because the client speaks the OpenAI-compatible protocol, a hosted provider is a config change, not a rewrite.

**Trade-offs / risks:** Local 7B models are less reliable at strict JSON, so schema validation plus retry-with-feedback matters more, and the eval will measure it honestly. First run downloads a large model.

**Evidence:** `https://docs.github.com/en/github-models` ("GitHub Models has been fully retired", July 30, 2026); catalog endpoint returned HTTP 200 with body `OK`.

**AI concepts demonstrated:** Provider abstraction (code against an interface, not a vendor). Vendor-risk mitigation.

**Interview talking point:** "My original LLM provider was shut down mid-project. Because I'd put it behind an interface, the pivot to a local model took a config change plus one adapter."

**Likely follow-up questions:**
1. How did you find out? - A smoke call to the catalog returned an unexpected body; I checked the official docs rather than assuming it was my bug.
2. Why not just pick OpenAI? - Cost and key requirement for anyone reproducing the project; the interface still allows it.
3. What would you change for production? - Use a hosted model with SLAs and compare quality and cost in the eval.

**Next steps:** Complete Task 3 against the OpenAI-compatible protocol.

---

## [2026-11-27] Task 3: Provider interfaces and LLM client

**What was done:** Added `app/providers/`: `llm.py` (types, `StructuredLLM` with schema validation and retry-with-feedback, `CachingBackend`), `openai_compat.py` (HTTP backend for Ollama and other OpenAI-compatible servers), `fakes.py`, `factory.py`; settings for `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_CACHE_DIR`; an opt-in live test; an `ollama` profile in `docker-compose.yml`.

**Why (problem / goal):** Every pipeline stage needs a dependable way to get schema-valid JSON from an LLM, with usage tracked and tests that never hit a real model.

**Expected output:** `structured(system, user, SchemaModel)` returns a validated object plus token counts and latency; invalid replies trigger up to 2 retries that include the validation error; identical requests replay from a disk cache.

**Actual outcome:** 13 tests pass (validation, schema included in prompt, retry then success, failure after retries, JSON extraction from fences, cache replay, HTTP parsing and error wrapping), 1 live test skipped by design; ruff and mypy clean. Not yet verified: a real Ollama response, and the Compose `llm` profile (no Docker or Ollama installed).

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Provider SDK's native structured output (JSON schema mode) | Stronger guarantees on supported models | Not uniform across Ollama, Gemini and OpenAI; couples code to one vendor |
| Instructor / LangChain | Less code | Extra dependency; hides the retry logic I want to explain and test |
| Layered design (transport / cache / schema+retry) | Each layer testable and swappable | More code than a single function |

**Why this path:** Putting schema injection, validation and retry in one provider-independent class keeps behavior identical across models, and splitting transport and cache out lets tests and evals use fakes and replays. Owning the retry loop is also good interview material.

**Trade-offs / risks:** `response_format: json_object` plus a schema in the prompt is a weaker guarantee than native schema enforcement; retries cost extra tokens. The cache key covers model and messages only, so changing server-side parameters will not invalidate it.

**Evidence:** `trip-hub/backend/tests/test_llm_provider.py`, `trip-hub/backend/app/providers/llm.py`. Test run: 13 passed, 1 skipped.

**AI concepts demonstrated:** Structured output (forcing an LLM to answer in a machine-checkable schema); validation-and-retry loop (feeding the validation error back so the model can self-correct); response caching for reproducible evals; token and latency tracking for cost analysis.

**Interview talking point:** "I treat LLM output as untrusted input: it's validated against a Pydantic schema, and on failure the exact error goes back to the model for a corrected answer, up to two retries."

**Likely follow-up questions:**
1. Why retry with the error message? - It gives the model concrete feedback, which usually fixes missing or mistyped fields cheaply.
2. How do you keep tests deterministic? - Fake backend for unit tests and a disk cache that replays recorded responses for evals.
3. What if the model never returns valid JSON? - After max retries it raises `LLMError`; callers can flag the source for manual review instead of crashing.

**Next steps:** Task 4: the extract stage using this client; install Ollama or Docker and run the live smoke test (`RUN_LIVE=1`).

---

## [2026-11-27] Task 4: Extract stage

**What was done:** Added `PlaceCandidate` / `ExtractionResult` schemas (`schemas/place.py`), the extraction prompt (`pipeline/prompts.py`), and `extract_places(source, llm)` (`pipeline/extract.py`). Added five fixture itineraries (bullets, prose, table, typos, mixed Japanese/English) and `tests/test_extract.py`.

**Why (problem / goal):** Stage 1 of the pipeline: turn one messy itinerary into structured places so later stages can geocode and merge them.

**Expected output:** For each source, a list of places with name (typos fixed), verbatim mention, city, country, day, notes and a 0-1 confidence; generic words like "lunch" are excluded; empty input returns an empty list without calling the model.

**Actual outcome:** 21 backend tests pass (8 new): each of 5 fixtures produces the expected place names, empty input skips the LLM, out-of-range confidence triggers a retry, persistent bad output raises `LLMError`. Important limit: the fixture replies are hand-written simulations of a model, not recorded model output, so these tests prove the pipeline logic, not extraction quality. Real quality: Not yet verified; it is measured in Task 7.

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Regex/rule-based parsing | Fast, free, deterministic | Breaks on prose, tables and multilingual text |
| One LLM call per source (chosen) | Handles any format; provenance per source | One call per source costs time and tokens |
| One call for all sources at once | Fewer calls; model sees all context | Loses per-source provenance; long prompts hurt small local models |

**Why this path:** The task is exactly where LLMs beat rules (varied formats, typos, mixed languages). Per-source calls keep provenance, which the merge stage needs to detect conflicts, and keep prompts short for a small local model. A `mention` snippet and `confidence` are kept so downstream stages can audit and flag doubtful places.

**Trade-offs / risks:** Normalization (typo fixing) currently happens inside the extraction prompt, which a small model may do inconsistently. The model may hallucinate places or miss some; the eval will measure precision and recall.

**Evidence:** `trip-hub/backend/tests/test_extract.py`, `tests/fixtures/extract/*.json`, `app/pipeline/prompts.py`.

**AI concepts demonstrated:** Prompt engineering with explicit rules and negative examples ("not generic words like lunch"); structured extraction; confidence scores for downstream triage; provenance tracking.

**Interview talking point:** "Each source is extracted separately with a verbatim mention and a confidence score, so the merge stage can trace and audit every place instead of trusting a blended list."

**Likely follow-up questions:**
1. How do you know extraction is accurate? - Task 7 builds a labeled eval set and reports precision, recall and F1; the current fixtures only test the logic.
2. Why not fine-tune? - Prompting plus validation is cheaper and enough to start; fine-tuning would be considered if the eval shows consistent errors.
3. How do you handle hallucinated places? - Geocoding must find them, low confidence is flagged, and users review flagged items.

**Next steps:** Task 5: geocode stage with cache and ambiguity flags.

---

## [2026-11-27] Task 5: Geocode stage

**What was done:** `providers/nominatim.py` (Nominatim client, User-Agent, 1 req/s lock+throttle), `providers/geocode_cache.py` (DB cache wrapper), `models/geocode_cache.py` + migration `0002`, and `pipeline/geocode.py` (`geocode_place`, returns `ok` / `needs_review` / `not_found` plus candidates).

**Why (problem / goal):** Stage 3: turn place names into coordinates. Names like "Central Station" exist in many cities, so a wrong silent guess would corrupt the map.

**Expected output:** One candidate -> ok. Several distinct candidates -> disambiguate by proximity to neighbouring stops, else by a clear prominence margin, else `needs_review` listing all candidates. Repeat queries hit the cache, not the network.

**Actual outcome:** 32 backend tests pass (11 new): parsing and User-Agent, HTTP error, rate limit, cache hit, single/none/near-duplicate results, "Central Station" flagged, neighbour disambiguation, prominence. Migration applied on SQLite. Limit: fixtures are hand-written Nominatim-shaped rows; the live API and Postgres were not exercised. Real accuracy: Not yet verified (Task 7).

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Ask the LLM for coordinates | No extra service | Hallucinated coordinates; not verifiable |
| Google Places | Best quality | Paid, key needed |
| Nominatim + cache (chosen) | Free, real map data, auditable | 1 req/s, weaker POI coverage |

**Why this path:** Geocoding is a tool call, not LLM reasoning: coordinates must come from real data. The provider is an interface, so Google can be swapped in. Flagging ambiguity keeps a human in the loop where the system is unsure.

**Trade-offs / risks:** Thresholds (1 km same-place, 30 km neighbour radius, 0.15 importance margin) are untuned guesses until the eval. The cache has no expiry. Cache is shared across users (public data).

**Evidence:** `tests/test_geocode.py`, `app/pipeline/geocode.py`.

**AI concepts demonstrated:** Tool use / grounding instead of generation; human-in-the-loop on low confidence; caching and rate limiting external APIs.

**Interview talking point:** "I never let the LLM invent coordinates; it extracts names, a real geocoder resolves them, and ambiguous results are surfaced for review instead of guessed."

**Likely follow-up questions:**
1. How do you handle "Central Station"? - Neighbouring stops and country hints disambiguate; otherwise it is flagged with all candidates.
2. How is accuracy measured? - Within 500 m of gold labels in the Task 7 eval.
3. Why cache in the DB? - Respect the 1 req/s policy and make eval runs repeatable.

**Next steps:** Task 6: merge and dedupe across sources.

---

## [2026-11-27] Task 6: Merge and dedupe stage

**What was done:** `pipeline/merge.py` (`merge_places`, `MergedPlace` with per-source provenance and `day_conflict`), an LLM adjudication prompt (`SAME_PLACE_SYSTEM`), and `tests/test_merge.py`.

**Why (problem / goal):** Several sources list the same place under different spellings or languages. The user wants one clean list, without merging genuinely different places.

**Expected output:** Clear duplicates merge with no LLM call; clearly different places stay separate; only borderline pairs (e.g. "Eiffel Tower" vs "Tour Eiffel" at the same coordinates) go to the LLM; every merged place lists which sources mentioned it and flags conflicting days.

**Actual outcome:** 43 backend tests pass (11 new): exact dupes, typo variant, translation via LLM, LLM says no, same name far apart (chains), day conflict, same-source entries never merged, ungeocoded merge by name+city, conflicting cities stay apart. The LLM is a fake in tests. Real accuracy: Not yet verified (Task 7). A first run exposed a bug (same name in different cities without coordinates went to the LLM); fixed by treating conflicting cities as different.

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| LLM judges every pair | Simple, handles translations | O(n^2) calls, slow, costly, non-deterministic |
| Rules only (distance + name) | Fast, free, explainable | Misses translations, merges same-building places |
| Rules first, LLM for borderline (chosen) | Cheap, auditable, handles hard cases | Thresholds need tuning |

**Why this path:** Cheap deterministic checks resolve most pairs; the model is spent only where rules are unsure. If the LLM fails, entries stay separate (a duplicate is safer than a wrong merge).

**Trade-offs / risks:** Thresholds (0.5 km, 2 km, name similarity 0.6/0.85/0.9) are untuned guesses. Merging is greedy and order-dependent. Two entries from the same source are never merged, so a source that lists a place twice keeps both.

**Evidence:** `tests/test_merge.py`, `app/pipeline/merge.py`.

**AI concepts demonstrated:** Hybrid rules + LLM routing (cascade); LLM-as-judge for entity resolution; graceful degradation on model failure; provenance.

**Interview talking point:** "Entity resolution is a cascade: geo distance and name similarity decide the obvious pairs for free, and the LLM only sees the ambiguous ones, which keeps cost and latency down and the behaviour explainable."

**Likely follow-up questions:**
1. How do you tune thresholds? - Task 7 eval reports pairwise precision/recall; thresholds are adjusted against it.
2. What if the LLM is wrong? - Errors default to "not same"; provenance lets a user see and split merges in the review UI (Task 8).
3. Why not embeddings? - A reasonable next step for name similarity across languages; not needed for v1.

**Next steps:** Task 7: labeled dataset and eval harness (also picks the default Ollama model).

---

## [2026-11-27] Task 7: Eval harness and dataset (partial: no live baseline yet)

**What was done:** `app/pipeline/orchestrate.py` (extract -> geocode -> merge pipeline), `backend/evals/` with `data/cases.json` (15 hand-written itineraries, 2 sources each, 6-7 gold places with coordinates), `metrics.py` (precision/recall/F1, name matching, pairwise clustering F1), `oracle.py`, `run.py` (CLI, Markdown report with error analysis, `--live`, repeatable `--model` to compare models), `make eval`, and tests.

**Why (problem / goal):** Without measurements I cannot claim the pipeline works or choose the Ollama model. The eval is the portfolio's evidence.

**Expected output:** `python -m evals.run` writes `evals/results/<label>.md` with extraction F1, geocode accuracy (500 m), merge pairwise F1, schema-valid rate, tokens, latency, and a list of every miss.

**Actual outcome:** Oracle mode (answers taken from the gold labels) scores 1.0 on all metrics for all 15 cases, which proves the plumbing and scoring are consistent. 62 backend tests pass. **No real model has been evaluated**: Ollama is not installed here, so there is no baseline and no claim about target attainment. Not yet verified: live LLM runs, live Nominatim, and the gold coordinates against OpenStreetMap (they are author-estimated).

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Eyeball outputs | Zero effort | Not repeatable, no numbers |
| Eval with a fake model returning canned answers | Deterministic | Would measure my fixtures, not the model |
| Gold labels + metrics + oracle plumbing check (chosen) | Honest, repeatable, ready for any model | Real numbers need a live run |

**Why this path:** The harness is model-agnostic, so the same command measures any Ollama model or hosted model. The oracle run guards against scoring bugs without pretending to be a baseline. LLM and geocoder responses are cached, so a live run can be replayed offline afterwards.

**Trade-offs / risks:** 15 cases are small and author-written (famous landmarks, so likely easier than real messy input). Gold coordinates may be off by a few hundred metres for large sites. Name matching uses string similarity (threshold 0.7), which can mis-score. Dataset is a shared test set: tuning prompts against it overfits, so hold some cases out later.

**Evidence:** `backend/evals/`, `tests/test_eval_metrics.py`, `evals/results/oracle.md`.

**AI concepts demonstrated:** Evals as the core of LLM engineering; precision/recall/F1; pairwise clustering metrics; gold datasets; oracle (upper-bound) runs; model comparison; response caching for replayable evals.

**Interview talking point:** "I built the eval harness before tuning anything: gold-labelled itineraries, separate metrics per stage so I know which stage fails, and an oracle run that validates the scorer itself."

**Likely follow-up questions:**
1. How do you know the eval is trustworthy? - The oracle run must score 1.0, metric functions have unit tests, and the report lists every miss for manual inspection.
2. What would you do with a bigger budget? - More and messier cases, a held-out split, human-verified coordinates, LLM-as-judge for borderline matches.
3. Why separate metrics per stage? - To localise failures (extraction vs geocoding vs merge) instead of one opaque score.

**Next steps:** Install Ollama (`ollama pull qwen2.5:7b-instruct`) and run `python -m evals.run --live --model qwen2.5:7b-instruct`; commit the baseline report with analysis; then the Pipeline checkpoint.

---

## [2026-11-27] Task 8: Import flow API and review UI

**What was done:** Backend: `places` and `import_runs` tables (migration `0003`), `POST /trips/{id}/import`, `GET/DELETE /trips/{id}/places`, `POST .../places/{id}/resolve`, and injectable `get_llm` / `get_geocoder` dependencies. Frontend: `Import` page (paste N sources), `PlaceList` component (grouped by day, flagged places show candidate buttons), API client, and trip selection in `App`.

**Why (problem / goal):** Connect the pipeline to a user flow: paste sources, get one merged list, fix the places the system was unsure about.

**Expected output:** Import saves merged places plus a run record (model, tokens, latency, failed sources). Ambiguous places arrive as `needs_review` with candidates; the user's choice sets coordinates and marks them `ok`. One unreadable source does not block the others.

**Actual outcome:** 67 backend tests pass (5 new API tests with a fake LLM and geocoder: merge with provenance and day conflict, ambiguity resolution, partial failure, unknown trip, delete) and 8 frontend tests pass (including candidate selection and import flow); lint, type-check and build are clean. Migration `0003` applies on SQLite. Not yet verified: a real manual run with an LLM and Nominatim, Postgres, and cascade deletes (SQLite does not enforce foreign keys).

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Preview only, save on a final "Save" click | User confirms everything | Needs draft state and a second endpoint |
| Save at import, edit afterwards (chosen) | Simple, nothing is lost on refresh | Re-importing appends duplicates |
| Background job queue | Handles slow LLMs | Heavy for v1 |

**Why this path:** Saving immediately keeps the API small and makes run records trivial; the review step is "resolve flagged places". Dependencies are injectable so tests never hit the network, and `places.provenance` keeps the audit trail for every merged item.

**Trade-offs / risks:** The import request is synchronous, so a slow local model means a long wait with only a "Importing..." label. Importing twice duplicates places (no cross-import merge yet). There is no manual place entry or day editing. Stored candidates and provenance are JSON columns (simple; not queryable by field).

**Evidence:** `backend/tests/test_imports.py`, `frontend/src/components/PlaceList.test.tsx`, `frontend/src/pages/Import.test.tsx`.

**AI concepts demonstrated:** Human-in-the-loop review of low-confidence output; run records for observability (tokens, latency, failures); graceful partial failure; dependency injection for testable AI components.

**React concepts practised:** Controlled inputs for an array of textareas; lifting state up (App owns the selected trip, PlaceList reports events to its parent); `useEffect` with a dependency array; immutable state updates.

**Interview talking point:** "The model never gets the last word on ambiguous places: they come back flagged with candidates and the user decides, and every import records its model, tokens and latency."

**Likely follow-up questions:**
1. What if the LLM is slow? - Move import to a background job with polling or streaming progress; the run record already exists.
2. How do you avoid duplicates on re-import? - Run the merge stage against existing trip places too (planned improvement).
3. Why JSON columns? - Fast to build for audit data; promote to tables if we need to query them.

**Next steps:** Task 9: Leaflet map view. The Pipeline checkpoint still needs the live baseline.

## [2026-11-27] Task 9: Map view

**What was done:** Added Leaflet via react-leaflet. New `TripMap` component draws saved places as circle markers coloured by day (grey if no day), with popups (name, day, review/conflict notes, source ids). Flagged places (`needs_review`/`not_found` or a day conflict) get a larger marker with a thick dashed black ring. Places without coordinates are skipped with a count message. New `Trip` page composes the map and the Import page; `Import` reports its place list through an optional `onPlacesChange` prop so the map stays in sync. `App` renders `Trip`.

**Why (problem / goal):** Users need to see the merged places spatially and spot the ones that need attention.

**Expected output:** Map auto-fits to the markers; colours differ per day; flagged markers are visibly distinct.

**Actual outcome:** Vitest: 10 tests pass (2 new for marker count, unlocated message, colour and flagged stroke); lint and build clean. Manual browser check and live OSM tiles: Not yet verified.

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Default Leaflet image markers | Familiar look | Icon assets break under bundlers; colour per day needs custom icons |
| CircleMarker (chosen) | No image assets, easy colour/stroke styling | Less pin-like |
| Lift places state into Trip page | Single source of truth | Larger refactor of Import and its tests |

**Why this path:** CircleMarkers avoid asset issues and make colour and flagging a style prop. A callback prop was the smallest change to keep the map in sync.

**Trade-offs / risks:** Only 7 day colours (cycle after); colour is not the only flag signal (size, dash) but accessibility is not audited. Tiles need network.

**Evidence:** `frontend/src/components/TripMap.tsx`, `TripMap.test.tsx`, `pages/Trip.tsx`.

## [2026-11-27] Task 10: Transport recommendations

**What was done:** `providers/ors.py` (OpenRouteService client for driving-car, foot-walking, cycling-regular), `providers/route_cache.py` + `route_cache` table and migration 0004 (shared cache keyed by profile and 5-decimal coordinates, "no route" cached too), `pipeline/transport.py` (options, cost estimates, recommendation rules), `GET /trips/{id}/legs` (consecutive located places in itinerary order), and the UI: `api/transport.ts`, `components/Legs.tsx`, wired into `pages/Trip.tsx`. `ORS_API_KEY` is read from settings; without it the endpoint returns 502 and the UI shows a hint.

**Why (problem / goal):** Show how to get between consecutive stops with distance, duration, cost and one recommended option.

**Expected output:** Per leg: walk/cycle/drive/transit options and a short rationale.

**Actual outcome:** Backend 78 passed, 1 skipped; ruff and mypy clean. Frontend 12 tests pass; lint and build clean. A real ORS call: Not yet verified (no API key used). Costs are rough constants (drive 0.15 USD/km, transit 1.5 USD + 0.10 USD/km), not quotes.

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| LLM writes the recommendation | Flexible wording | Non-deterministic, costs tokens, hard to test |
| Rules (chosen) | Deterministic, testable | Thresholds are guesses |
| Real transit API | Accurate | Needs another provider; ORS has no transit profile |

**Why this path:** Routing is a deterministic tool call, so the recommendation is rule-based and unit-testable. Transit is derived from the drive leg (1.6x time plus 10 min wait) and flagged approximate.

**Trade-offs / risks:** Legs are fetched on each places change (cached after the first call, but 3 ORS requests per new leg; free tier has rate limits). Legs link consecutive places across days. Thresholds (walk 20 min, cycle 30 min and 8 km) untuned. Costs are in USD, not the trip's home currency.

**Evidence:** `backend/tests/test_transport.py`, `frontend/src/components/Legs.test.tsx`.

## [2026-11-27] Task 11: Booking parsing

**What was done:** `schemas/booking.py` (extraction, update and read models), `models/booking.py` plus migration 0005, `pipeline/bookings.py` (prompt, `extract_booking`, PDF text via pypdf), `api/bookings.py` (paste, upload, list in timeline order, PATCH, DELETE), and the UI `api/bookings.ts` and `pages/Bookings.tsx` (paste or upload, low-confidence warning, inline edit), shown on the trip page. Added `python-multipart` and `pypdf`.

**Why (problem / goal):** Flight and hotel confirmations should become structured, editable trip data (and later feed expenses).

**Expected output:** A pasted or uploaded confirmation becomes a booking with type, provider, dates, route, code and cost; wrong parses can be corrected.

**Actual outcome:** Backend 89 passed, 1 skipped; ruff and mypy clean. Frontend 15 tests pass; lint and build clean. Tested with 4 sample confirmations using simulated model replies, so real-model parsing quality: Not yet verified. **Image uploads are not supported** (the LLM client is text-only and there is no OCR); the API returns 415 telling the user to paste text. Scanned PDFs without a text layer return 422.

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Vision model for images | Handles screenshots | Needs a multimodal backend; Ollama default is text-only |
| OCR (Tesseract) | Local | Heavy system dependency, hurts Docker simplicity |
| Reject images with a clear message (chosen) | Honest, simple | Acceptance criterion for images unmet |

**Why this path:** Keeps the pipeline text-in, schema-out like the other stages, reusing `StructuredLLM` retries.

**Trade-offs / risks:** Spec acceptance mentions images; this is a known gap to close with a vision model or OCR. Dates without a year depend on the model. Only a handful of fields are editable in the UI (provider, dates, cost, currency). Booking costs are not yet converted to the home currency (Task 12).

**Evidence:** `backend/tests/test_bookings.py`, `frontend/src/pages/Bookings.test.tsx`.

## [2026-11-27] Task 12: Expenses tab

**What was done:** `models/expense.py` plus migration 0006, `app/data/fx_rates.json` (static, approximate, per-USD), `lib/fx.py` (convert via USD), `lib/summary.py` (totals), `api/expenses.py` (create, list, delete, `GET /summary`), and `pages/Expenses.tsx` (form, table, totals) on the trip page. Bookings with a cost appear in the summary as read-only items (flight to transport, hotel to lodging) on their start date, computed at read time rather than copied.

**Why (problem / goal):** One place to see trip spend by category, day and currency in the home currency.

**Expected output:** Totals match a hand calculation; items in a currency without a rate are shown but excluded from totals.

**Actual outcome:** Backend 93 passed, 1 skipped; ruff and mypy clean. A test checks the seed-style trip against a hand calculation (EUR 187.40 to MYR = 916.63; total 3486.63 MYR). Frontend 17 tests pass; lint and build clean. Real exchange rates: Not applicable, the file is static and illustrative (as of 2026-11-27) and is not live data. The spec's real seed trip (Task 13) does not exist yet, so the hand calculation uses test data.

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Copy booking costs into expenses | Simple queries | Edits to a booking drift out of sync |
| Merge at read time (chosen) | Single source of truth | Slightly more query logic |
| Live FX API | Accurate | Network dependency, not reproducible in tests |

**Why this path:** Reproducible totals and no duplicated data matter more than rate accuracy for a demo.

**Trade-offs / risks:** Only 8 currencies in the rates file. Floating-point money (rounded to 2 dp at output; a Decimal column would be more correct). "By day" groups by calendar date, not trip day number. The Expenses section does not refresh when a booking is added in the Bookings section until it reloads.

**Evidence:** `backend/tests/test_expenses.py`, `frontend/src/pages/Expenses.test.tsx`.

## [2026-11-29] Transport: keyless routing fallback

**What was done:** The user could not reach openrouteservice.org, so routing no longer needs an ORS key. `providers/osrm.py` adds `OSRMRouter` (public demo server, driving only), `EstimatingRouter` (walk and cycle derived from the driving distance at 5 and 15 km/h, marked approximate), `StraightLineRouter` (haversine times 1.3 at fixed speeds, offline) and `FallbackRouter`. `deps.get_router` uses ORS if `ORS_API_KEY` is set, otherwise OSRM, and falls back to straight-line on any routing error. `RouteResult`/`TransportOption` carry an `approximate` flag shown in the UI.

**Why (problem / goal):** Transport legs should work without a key the user cannot get.

**Actual outcome:** I fetched the OSRM demo server directly for one Paris route: `foot` and `bike` returned the same 5179 m driving result as `driving`, so it only serves driving; hence the estimates. Backend 99 passed, 1 skipped; ruff and mypy clean; frontend 17 tests, lint and build clean. A live call from the app itself: Not yet verified.

**Trade-offs / risks:** The OSRM demo server is for light use only and has no uptime guarantee. Walking and cycling times ignore terrain and foot paths. The route cache stores OSRM driving results under the same key as ORS ones.

---

## [2026-11-29] Task 7: Live Qwen baseline

**What was done:** Stopped the previous still-running eval at the user's rerun request, then evaluated all 15 itineraries / 30 sources against local Ollama `qwen2.5:7b-instruct` and Nominatim. Preserved existing caches and enabled HTTP request logging for visible progress. Saved the generated report and added run-context caveats; updated the todo and handoff without changing application code, prompts, labels or thresholds.

**Why (problem / goal):** Replace the oracle-only plumbing result with evidence from a real model and geocoder, and finish the requested run without two evaluations competing for Ollama.

**Expected output:** A complete Markdown report with extraction, geocode, merge and schema metrics, usage and error analysis.

**Actual outcome:** Exit code 0. Extraction F1 0.972, geocode accuracy within 500 m 0.868, merge pairwise F1 0.915 and schema-valid rate 1.000, meeting targets 0.85 / 0.85 / 0.85 / 0.98. First-try schema validity was 1.000. Reported usage: 30,515 tokens and 1801.6s summed LLM latency. The baseline report and 42 LLM recordings are included in this change at the user's request; Task 7 is marked complete, while the human Pipeline checkpoint remains open.

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Leave the previous run active | Avoid restarting | Does not perform the requested rerun; had no final report |
| Restart with existing caches (chosen) | Reuses completed work, reduces CPU time and external requests | Not a cold-run latency benchmark |
| Clear caches before restarting | Entirely fresh responses | Discards recorded evidence and repeats slow calls unnecessarily |

**Why this path:** Replaying real cached responses preserves the harness's normal behaviour while finishing missing work through live services. Explicit process-local configuration kept the runtime model on Ollama, independent of the CLI assistant model.

**Trade-offs / risks:** Aggregate success hides bad individual results: Nishiki Market and West Lake are marked `ok` despite errors of 11,102.2 km and 1,759.1 km. Some apparent extraction false positives (Montmartre, Sistine Chapel, Westminster) are actually present in the input but missing from the gold lists. Gold coordinates remain author-estimated. Geocode and merge scores are conditional on extraction matches. Cached calls contribute zero latency and their recorded tokens are counted; this is not total elapsed time or a cold performance measurement. Local Ollama has no per-token API charge, but electricity/hardware costs were not measured.

**Evidence:** `backend/evals/results/qwen2.5_7b-instruct.md`; captured responses under `backend/evals/fixtures/`. Command from `backend`: `.\.venv\Scripts\python -m evals.run --live --model qwen2.5:7b-instruct` (executed through `runpy` with HTTP logging enabled and `LLM_BASE_URL=http://localhost:11434/v1`).

**AI concepts demonstrated:** Live evaluation measures the real model/tool pipeline rather than oracle answers; per-stage metrics separate extraction, geocoding and merge failures. Error analysis also checks the labels and scorer instead of assuming every discrepancy is a model failure.

**Interview talking point:** "The local-model baseline meets all four aggregate targets, but I inspected the errors and found confident wrong-location matches and incomplete labels. Passing a threshold is evidence, not a substitute for reviewing failures."

**Likely follow-up questions:**
1. Does this mean the pipeline is production-ready? - No; wrong-location matches and label quality need review, and the browser flow is not yet verified.
2. Is the latency a clean model benchmark? - No; the rerun reused recorded responses and reports only summed uncached LLM-call latency.
3. Why not tune the prompt immediately? - First separate label/scorer problems from actual model errors, and avoid tuning against the same evaluation set.

**Next steps:** Review wrong-location matches and labels with the user. Keep the Pipeline checkpoint open until human review, then do the Features browser walkthrough.

---

## [2026-11-30] React UI refresh

**What was done:** Replaced Vite starter styles with shared colour, spacing, form and focus styles. Added a trip-library sidebar, original compass/map artwork, a useful unselected-trip view, section navigation, a desktop itinerary/map split, day legends, booking cards and a keyboard-scrollable expense table. Added clear trip-loading feedback and cleared the workspace only when its selected trip is successfully deleted. Updated the page title and favicon; no new dependencies or backend changes.

**Why (problem / goal):** The user wanted a more polished UI and examples to learn from. They chose to keep React after considering Angular; a framework rewrite would not itself improve the visual design.

**Expected output / design contract:** The screen's job is to collect and review a trip, not sell a travel service. Start by creating or opening a trip, then import and review places. Use a warm light theme with forest-green actions, restrained borders, clear headings and readable controls. Keep all existing actions, error messages, low-confidence warnings and approximate-route labels. Stack the workspace on smaller screens; scroll wide tables inside their own region. Reject copied branding, stock-photo dependencies, decorative gradients and new state-management/UI libraries.

**Actual outcome:** Frontend: 20 tests passed; lint and production build passed. In isolated headless Chrome, inspected populated and empty states, map tiles, bookings and expenses. At widths 320, 768, 1024 and 1440, document width matched the viewport without horizontal overflow. Browser console had no errors/warnings; inputs and accessibility-tree controls had names; keyboard Tab reached the skip link first and Enter moved focus to the workspace. Found and fixed a tablet overflow caused by an absolutely positioned screen-reader label escaping the expense scroll container; positioning the container fixed the cause rather than hiding page overflow. Control borders were darkened to 3.44:1 contrast against white.

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Migrate to Angular | Learn a different framework | Rewrites functioning screens and tests without guaranteeing better design |
| Add a component framework | Ready-made components | Extra dependencies and a larger migration than this visual refresh needs |
| Keep React, use shared CSS and semantic HTML (chosen) | Small runtime cost, preserves tested flows | Requires maintaining the visual tokens and checking responsive layouts |

**Why this path / references:** Public pages from [Wanderlog](https://wanderlog.com/) (itinerary and map together), [TripIt](https://www.tripit.com/web) (organised booking details) and [Airbnb](https://www.airbnb.com/) (scannable destination information) supplied reference patterns, not assets or exact layouts. The supplied Dribbble page was blocked by bot verification and was not used as a viewed design.

**Trade-offs / risks:** This is a light-theme refresh, not a full accessibility certification or mobile-device test. Browser data was synthetic and supplied through request interception; it did not modify the user's database or run a new live LLM import. Backend and geocoding issues remain unchanged. Booking cost changes still require a refresh in Expenses, now stated in the UI. The existing untracked `backend/dev.db` was left untouched and out of commits.

**Evidence:** `frontend/src/App.test.tsx`, `frontend/src/pages/Trips.test.tsx`, existing frontend suites, and before/after screenshots in the session artifacts. Commands from `frontend`: `npm test`, `npm run lint`, `npm run build`. Browser inspection used Chrome DevTools Protocol directly with an isolated profile because Chrome DevTools MCP was not available.

**AI concepts demonstrated:** Human review remains part of the interface: location ambiguity, conflicting days, low-confidence bookings and approximate transport results are visible rather than disguised by a polished presentation.

**Interview talking point:** "I improved the existing React interface instead of changing frameworks, and verified both its interactions and its rendered layout. The design makes uncertainty visible instead of making model output look more trustworthy than it is."

**Likely follow-up questions:**
1. Why no UI component library? - Native controls and shared CSS were enough for the current screens without adding a dependency or rewriting their behaviour.
2. How was responsive behaviour checked? - An isolated real browser measured overflow at four widths and captured the map, forms and expense table.
3. Is this the full product sign-off? - No; live import/bookings and the human Features checkpoint are still pending.

**Next steps:** User visual review at `http://localhost:5173`; then investigate the geocoding failures and finish the human Pipeline/Features reviews before Tasks 13-14.

---

## [2026-11-30] Map mouse-wheel zoom

**What was done:** Enabled `scrollWheelZoom` on `TripMap` and added a regression test using the real Leaflet map.

**Why (problem / goal):** The user requested scroll up to zoom in and scroll down to zoom out. The UI refresh had explicitly disabled wheel zoom.

**Expected output:** Wheel input over the map changes zoom; wheel input elsewhere scrolls the page normally.

**Actual outcome:** The new test first failed with zoom unchanged at 14. After enabling the option, all 21 frontend tests, lint and the production build passed. In isolated Chrome with synthetic trip data, native wheel input changed zoom 14 -> 15 -> 14 without scrolling the page. Wheel input outside the map scrolled the page 240 px without changing zoom; no console errors/warnings.

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Keep wheel zoom disabled | Avoids accidental map zoom during page scrolling | Does not satisfy the requested interaction |
| Enable Leaflet's native handler (chosen) | Existing direction, limits and pointer handling; no new dependency | Scrolling over the map now zooms instead of moving the page |

**Why this path:** Reuse the map library's built-in interaction rather than add a global wheel listener or custom zoom logic.

**Trade-offs / risks:** Move the pointer outside the map to scroll the page. Refresh an already-open page to recreate the map with its updated initialization option. The browser check used synthetic API responses and left the user's database untouched.

**Evidence:** `frontend/src/components/TripMap.tsx`, `TripMap.test.tsx`; commands: `npm test`, `npm run lint`, `npm run build`. Browser screenshot: session artifact `map-wheel-verified.png`. The first build caught an unknown mock-context type in the test; an explicit `instanceof Map` guard fixed it without a cast.

**AI concepts demonstrated:** None added; this is a UI interaction change.

**Interview talking point:** "I reused Leaflet's wheel handler and verified both zoom directions and the boundary between map interaction and page scrolling."

**Likely follow-up questions:**
1. Why no custom event listener? - Leaflet already implements wheel direction, zoom limits and pointer positioning.
2. Does this zoom the whole webpage? - No; only the map responds while the pointer is over it.

**Next steps:** Refresh `http://localhost:5173` and try the map; existing Pipeline/Features review work remains open.

---

## [2026-11-30] Top-three driving routes

**What was done:** Added a trip-scoped route recommendation endpoint and a React **Best routes** section. Users select 2–8 mapped places and a start; the server compares every visit order and returns up to three feasible routes, ranked by driving time with distance and IDs as deterministic tie-breakers. Cards show numbered stops, estimated minutes and kilometres. Input changes clear stale results; abandoned UI requests are aborted. Existing itinerary/day records remain unchanged.

**Why (problem / goal):** The user asked to try all combinations for five places and list the top three routes. The interview confirmed fastest estimated driving time, a chosen start, any finish and an eight-place cap, then the user explicitly requested implementation.

**Expected output:** Five selected places produce 24 visit orders; eight produce 5,040. Only distinct, trip-owned mapped places are accepted. Unreachable legs exclude candidate orders; no feasible order produces an explicit empty result. Any straight-line fallback flags the overall comparison and affected cards.

**Actual outcome:** Backend 133 tests passed / 1 live test skipped; frontend 27 passed; ruff/format/mypy and frontend lint/build passed. In isolated Chrome, the real UI called the real FastAPI endpoint backed by an in-memory test database and deterministic routing: the correct top three appeared after 24 orders and 16 directed lookups, with unchanged itinerary data. Fallback, empty, failure and retry states worked. Named controls and layouts at 320/768/1024/1440 were checked; no page overflow or JavaScript console errors/warnings. A separate live OSRM check with five public Paris landmarks returned 24 feasible orders and three road-based results, with no fallback; fastest was 2,333 seconds / 14,190.8 metres.

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Greedy nearest-next stop | Cheap for many places | Can miss the globally fastest order |
| Ask the LLM to choose an order | Easy natural-language explanation | No guarantee it considers every order or uses actual travel times |
| Exhaustive orders over cached directed costs (chosen) | Exact top three for the given pair estimates, easy to test at this size | Factorial growth requires the eight-place cap |

**Why this path:** Reuse the existing `Router` interface and cache instead of adding a paid API or solver dependency. Fetch each required directed edge once, serially to avoid sharing a SQLAlchemy session across concurrent tasks; exclude edges returning to the start, limiting eight places to 49 lookups. A 60-second deadline bounds slow provider work.

**Trade-offs / risks:** These are estimates, not live traffic predictions. Pairwise road costs do not model parking, arrival/departure headings, stops, opening hours or day schedules. Straight-line fallback can cross barriers and change the ranking, so it is visibly qualified. Public OSRM has no availability guarantee. The project still uses its existing default-user scoping, not production authentication. PostgreSQL/Docker and the complete live import/booking workflow remain unverified.

**Failures and corrections:** Type checking caught unsupported Testing Library `exact` options; string role names already match exactly, so the invalid options were removed. Review also reproduced a real cache race: itinerary legs and the new optimizer could fill the same edge concurrently and hit a unique-key error. The cache now rolls back the losing insert and reads the committed edge, rethrowing unrelated integrity failures when no matching row exists. A reversed-ranking mutation failed the five-place test as expected, then was restored.

**Evidence:** `SPEC-route-recommendations.md`, `backend/tests/test_route_recommendations.py`, `backend/tests/test_transport.py`, `backend/tests/test_osrm.py`, `frontend/src/components/RoutePlanner.test.tsx`; backend slice `1d4b9b1`. Commands: backend `python -m pytest -q`, `python -m ruff check .`, `python -m ruff format --check .`, `python -m mypy .`; frontend `npm test`, `npm run lint`, `npm run build`. Browser screenshots are session artifacts. The existing Starlette/httpx deprecation warning remains; no dependencies were changed.

**AI concepts demonstrated:** Deterministic optimization complements the LLM pipeline: the model extracts places, but code ranks orders from routing data. Uncertain geocoding and fallback estimates stay visible rather than being presented as guaranteed recommendations.

**Interview talking point:** "For up to eight places I can enumerate every order, so I can prove the top three for the travel-time matrix. The expensive part is obtaining the directed costs, not the 5,040 local comparisons, so I cache costs and keep failures explicit."

**Likely follow-up questions:**
1. Why not reuse the reverse journey's time? - One-way streets and other road restrictions make driving times directional.
2. Is the fastest result guaranteed? - Only for the supplied estimates and fixed-start model, not real traffic or opening-hour constraints.
3. What happens beyond eight places? - The request is rejected; a heuristic or other search strategy needs a separately agreed scope.

**Next steps:** With permission, restarted the existing API on 8000; its health and new endpoint are available, and the frontend on 5173 remains running. User review: refresh, open a trip, choose **Best routes**, select places/start and click **Find top 3 routes**. No user database data was changed for verification. Human Pipeline/Features reviews and Tasks 13–14 remain open.

---

## [2026-11-30] Selected-route transport

**What was done:** Added **Show transport for Route N** buttons, a visible selected state and a link to Getting around. The legs endpoint accepts optional ordered `place_ids`, validated against the current trip and default user. Getting around now loads only consecutive pairs in that selected order using the existing mode/cost/rationale logic. **Use itinerary order** restores the original view; planner changes and place edits invalidate selection.

**Why (problem / goal):** The user wanted to select each candidate route and have Getting around refresh its places and recommended transportation when switching routes.

**Expected output:** Selecting A -> C -> B shows A -> C then C -> B, not the saved A -> B -> C order. A later selection wins even if an older request completes last. No place/day records change.

**Actual outcome:** Backend 143 tests passed / 1 skipped; frontend 31 passed; ruff/format/mypy and frontend lint/build passed. Isolated Chrome exercised the real UI and FastAPI with in-memory places and fake routing: selected route order, walking/cycling recommendations, slow Route 1 followed by Route 2, errors, retry and restoring the original itinerary all worked. Place records were unchanged; controls had accessible names and layouts had no horizontal overflow at 320/768/1024/1440. No JavaScript console errors/warnings. The API was restarted and its new query parameter verified; the user's database was not changed during verification.

**Alternatives considered:**
| Option | Pros | Cons |
|---|---|---|
| Persist the selected order in places | One shared order everywhere | Changes the itinerary just to compare candidates |
| Return all transport modes for every candidate in the ranking response | Immediate switching | Extra provider work even for routes the user never selects |
| Fetch legs for the selected order (chosen) | Reuses existing recommendation rules/cache; keeps itinerary intact | Needs loading, retry and protection from stale responses |

**Why this path:** Lift the temporary route selection to the trip page and isolate transport fetching in `GettingAround`. A changed request identity remounts that component, clearing previous legs immediately. Abort and ignore superseded requests. The additive query preserves old callers that omit `place_ids`; selected queries are bounded to eight places and 60 seconds.

**Trade-offs / risks:** The order is optimized for driving, while per-leg recommendations may favor walking or cycling; the UI states this distinction. Client cancellation prevents stale display but does not guarantee immediate cancellation of server/provider work; selected requests have a server deadline. Saved itinerary data and ranking logic remain unchanged.

**Evidence:** `backend/tests/test_transport.py`, `backend/tests/test_route_recommendations.py`, `frontend/src/pages/Trip.test.tsx`; backend slice `f9c47f1`. The ordered-legs tests failed before implementation, returning saved-order pairs or accepting invalid selections. Browser screenshots are session artifacts. The browser helper needed bounded retries for a Windows port-file lock and explicit handling of canceled CDP interceptions; no application workaround was added.

**AI concepts demonstrated:** No new model calls. The interface connects deterministic route search to the existing transport recommendation rules and retains approximate labels.

**Interview talking point:** "Comparing alternatives should not overwrite the itinerary. I keep selection local, request only its ordered legs and prevent older asynchronous responses from replacing the current choice."

**Likely follow-up questions:**
1. Why preserve GET without a selection? - Existing callers still need transport for the imported itinerary.
2. How do you handle fast switching? - New inputs reset loading state, abort previous client requests and guard against late results.
3. Does choosing a route save it? - No; this is a temporary comparison view.

**Next steps:** Refresh `http://localhost:5173`, generate routes and choose **Show transport for Route N**. Human Pipeline/Features reviews and Tasks 13–14 remain open.

---

## [2026-11-30] Geocoding context guard

**What was done:** Reproduced both known failures from cached public results:
Nishiki Market matched a Maryland restaurant; West Lake selected Hangzhou over
other worldwide matches. Added a neighbour-distance guard, checked explicit
country filters locally and passed the trip region to unqualified searches.

**Why (problem / goal):** One result or high provider importance is not proof of
the intended destination. Both shortcuts bypassed the existing context heuristic.

**Expected output:** Unqualified remote candidates remain available for human
review, without a chosen coordinate. An explicitly named different city remains
valid on a multi-city trip.

**Actual outcome:** Four new assertions failed before the fix. Afterwards,
148 backend tests passed, one live test skipped; ruff, format and mypy passed.
Gold labels and the historical live report were not changed.

**Alternatives considered:** Globally trust the top result (unsafe); hard-code
landmark exceptions (does not generalize); require review on context conflict
(chosen, conservative and explainable).

**Why this path:** Reuse the existing 30 km neighbourhood threshold and candidate
review UI, without new services or extra requests.

**Trade-offs / risks:** Unqualified intercity trips may need review. This guards
the reproduced failure class; it does not prove all geocodes correct, repair old
saved places, or establish new live accuracy. Single first stops still lack
neighbour context.

**Evidence:** `tests/test_geocode.py`, `pipeline/geocode.py`,
`pipeline/orchestrate.py`, `api/imports.py`; read-only inspection of the existing
public-landmark cache.

**AI concepts demonstrated:** Context validation checks tool output against
known surrounding information before accepting it.

**Interview talking point:** "An aggregate target hid a catastrophic location
error. I reproduced it and made uncertainty explicit instead of tuning the gold
labels to improve the score."

**Likely follow-up questions:**
1. Why not force the closest place? - There may be no correct candidate.
2. Are multi-city routes rejected? - No; explicit destinations are preserved and
   uncertain ones remain reviewable.

**Next steps:** Finish seed/run history, booking gaps and release checks. Human
review of gold labels remains open.

---

## [2026-11-30] Task 13a: First-start sample

**What was done:** Added `python -m app.seed` to container startup after migrations.
An additive `seed_state` migration records initialization independently of trips.
The sample has five Paris landmarks, source provenance, two fictional bookings
and two expenses. Existing user trips are never modified or supplemented.

**Why (problem / goal):** Make a fresh checkout explorable without an LLM or keys.

**Expected output:** One sample trip on first initialization; EUR 690 total;
deleting the sample does not make it return on restart.

**Actual outcome:** Four focused tests pass, including the actual expense-summary
API and fresh SQLite migrations, downgrade/upgrade and seed. Lint, format and
types pass after fixing test import order. Docker/Postgres: not yet verified.

**Alternatives considered:** Seed on every empty database startup (surprising
after deletion); mark initialization once (chosen).

**Why this path:** A unique user-scoped marker also arbitrates concurrent seed
attempts. Sample data is not misrepresented as a real LLM run.

**Trade-offs / risks:** Native startup must run the documented seed command.
The marker survives trip deletion; restoring a demo is intentionally not automatic.

**Evidence:** `tests/test_seed.py`, `app/seed.py`, migration `0007`, `Dockerfile`.
An initial test edit accidentally placed assertions in the migration test; the
failure identified this and the assertions were moved to their intended test.

**AI concepts demonstrated:** Reproducible demonstration data without fabricated
model-performance evidence.

**Interview talking point:** "The demo works without paid services, and startup
never resurrects content the user deleted."

**Likely follow-up questions:**
1. Is sample booking data personal? - No; providers and confirmation codes are fictional.
2. Is the EUR 690 estimated by an LLM? - No; it is 180 + 420 + 50 + 40.

**Next steps:** Run-history API/UI and persisted cost estimates.

---

## [2026-11-30] Task 13b: Run history

**What was done:** Added a paginated, trip/user-scoped runs endpoint and a React
history section that refreshes after import. Migration `0008` adds nullable
`cost_usd`; configured input/output token rates produce a persisted estimate.

**Why (problem / goal):** Make model, tokens, latency, failures and cost visible
after a page reload, not only immediately after importing.

**Expected output:** Newest runs first, older-page navigation and explicit
loading/error/retry/empty states. Unknown historical costs never become zero.

**Actual outcome:** Backend 154 passed / 1 skipped; frontend 33 passed. Backend
lint/format/types and frontend lint/build passed. Full browser check remains in
the completion pass, not claimed here.

**Alternatives considered:** Recompute old costs using today's prices (misleading);
persist estimates at import (chosen); fabricate a sample model run (rejected).

**Why this path:** Optional rates default to unknown. Explicit zero rates are
appropriate for local Ollama's API charges, but do not measure hardware costs.

**Trade-offs / risks:** Tokens include cache replays; LLM latency is not wall time.
Failed-source costs remain unknown. Retry totals with mixed cache hits can
overestimate charges; these are estimates, not billing records.

**Evidence:** `tests/test_imports.py`, `tests/test_seed.py`,
`frontend/src/pages/Runs.test.tsx`; scoped pagination and unchanged historical
cost after a pricing change are covered.

**AI concepts demonstrated:** Observable inference usage with uncertainty preserved.

**Interview talking point:** "I distinguish measured usage, estimated cost and
missing data instead of reporting an attractive but unjustified zero."

**Likely follow-up questions:**
1. Are failed imports free? - Not necessarily; incomplete usage means cost is unknown.
2. Is latency end-to-end? - No; it is summed LLM latency, explicitly labeled.

**Next steps:** Booking image support and live expense refresh; complete browser
and release checks.

---

## [2026-11-30] Booking expense refresh

**What was done:** Booking add/edit/delete now invalidates the sibling expense
summary. Requests are aborted/ignored when superseded; loading and retry are
explicit, and the expense form is not remounted.

**Why (problem / goal):** Previously a successful booking change left old totals
visible until a browser reload.

**Expected output:** Totals update after every booking mutation while a partially
written manual expense remains intact.

**Actual outcome:** The integration regression failed on the old total before
the fix. All 10 targeted trip/booking/expense tests, lint and build now pass.

**Alternatives considered:** Reload the whole page (loses drafts); remount Expenses
(also loses drafts); invalidate only summary data (chosen).

**Why this path:** A parent revision connects siblings without a state library.

**Trade-offs / risks:** Totals still use illustrative static FX; the change does
not make transport/booking estimates real-time prices.

**Evidence:** `frontend/src/pages/Trip.test.tsx`, `Bookings.tsx`, `Expenses.tsx`.

**AI concepts demonstrated:** None added; reliable state synchronization around
model-extracted booking data.

**Interview talking point:** "I fixed the source of stale totals without using
a page refresh that would throw away the user's work."

**Likely follow-up questions:**
1. What if the reload fails? - Show an explicit error and retry.
2. Can an older request win? - Aborted responses are ignored.

**Next steps:** Image uploads and end-to-end browser verification.

---

## [2026-11-30] Booking images

**What was done:** Added PNG/JPEG/WebP uploads through an explicitly configured
`LLM_VISION_MODEL` on the existing provider. Pillow 13 validates file contents,
single-frame and 20-megapixel limits, applies orientation and rebuilds pixel-only
PNG data to strip metadata. Raw and normalized payloads are capped at 5 MB.
Images/replies bypass the disk cache. Schema validation/retry is reused.

**Why (problem / goal):** Close the original image-upload spec gap without
pretending the installed text-only model can read images or silently downloading
a large model.

**Expected output:** Valid images yield editable bookings; malformed/unsupported/
oversized images fail before a provider call. Missing vision configuration returns
503 with the setting name; model failure returns a sanitized 502.

**Actual outcome:** Backend 162 passed / 1 skipped; backend lint/format/types
passed after correcting import placement and an exception-type lint finding.
Eight targeted frontend tests plus lint/build passed. Provider refusal regression
first failed, then passed. No vision model was downloaded; live vision accuracy
is not yet verified.

**Alternatives considered:** Machine-wide OCR (user declined tool installation);
use the text model anyway (incorrect); opt-in vision with explicit errors (chosen).

**Why this path:** Preserves the existing OpenAI-compatible provider and typed
booking schema. No new external service or paid endpoint is introduced.

**Trade-offs / risks:** Scanned PDFs still need text extraction or conversion to
an image by the user. Models may misread small text; review remains essential.
Text-path response caching is unchanged; do not use real personal data in demos.

**Evidence:** `tests/test_bookings.py`, `tests/test_llm_provider.py`. Sources:
https://docs.ollama.com/api/openai-compatibility and
https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.open .
The OpenAI-compatible image part uses an inline base64 data URL, not a remote
URL supplied by the uploader.

**AI concepts demonstrated:** Multimodal structured extraction treats an image
as model input but validates the resulting booking with the same schema.

**Interview talking point:** "Supporting a file type is not enough: I validate
its content, strip metadata and make model capability an explicit requirement."

**Likely follow-up questions:**
1. Is a vision model bundled? - No; configuration never downloads one automatically.
2. Are images stored? - Not by this pipeline or its response cache.

**Next steps:** Offline eval regression gate, CI, docs and full workflow checks.

---

## [2026-12-01] Pivot: Preserve intercity geocoding

**What was done:** Replayed captured model and public geocoder responses against
the new guard. Restricted unqualified candidates to a consistent known neighbour
country when available, rather than requiring every stop to be within 30 km.

**Why (problem / goal):** The first guard incorrectly flagged Tirta Empul on a
multi-stop Bali trip and reduced geocode accuracy from 0.868 to 0.860.

**Expected output:** Preserve legitimate same-country intercity stops while
keeping the reproduced Nishiki Market and West Lake wrong-country cases reviewable.

**Actual outcome:** The focused regression failed before the refinement. Recorded
accuracy returned to 0.868 without changing gold labels. A deliberate inversion
of the country guard failed the regression again; the original file was restored
and its hash verified. The full backend suite then passed (168 passed, 3 opt-in
checks skipped); lint/format/types passed after formatting the new live check.

**Alternatives considered:** Lower the baseline (hides regression); exempt named
landmarks (overfits); use the existing country context (chosen).

**Why this path:** Context is more informative than a universal distance limit,
without new requests or dependencies.

**Trade-offs / risks:** Country context is not proof of the correct city. The
first unresolved stop still has no neighbour evidence; human review remains needed.

**Evidence:** `backend/tests/test_geocode.py`,
`backend/app/pipeline/geocode.py`, recorded evaluation report.

**AI concepts demonstrated:** Regression evaluation checks that a guardrail
fixes its target failure without sacrificing other valid cases.

**Interview talking point:** "My safety fix made a valid intercity example worse.
Recorded replay exposed it, and I repaired the rule rather than relaxing the score."

**Likely follow-up questions:**
1. Did you relabel examples to pass? - No; dataset and historical report are unchanged.
2. Is every geocode now correct? - No; uncertainty and label review remain explicit.

**Next steps:** Commit the deterministic replay gate and release automation.

---

## [2026-12-01] Task 14a: Recorded regression gate

**What was done:** Exported 122 public geocoder cache records into JSON and added
`python -m evals.run --recorded --check`, reusing the captured Qwen responses.
Missing recordings fail closed; the gate rejects partial datasets, nonfinite
scores, original-target failures and any drop from the recorded baseline.

**Why (problem / goal):** The gold-answer oracle only tests evaluation plumbing.
CI needs repeatable evidence of actual model outputs, without live service calls.

**Expected output:** Deterministic scores and a nonzero exit on regression, with
no network or model dependency.

**Actual outcome:** The full replay passed: extraction F1 0.97188755, geocode
accuracy 0.86776859, merge F1 0.91525424, schema validity 1.0. Unit checks cover
missing recordings, oracle distinction, small drops and invalid numbers.

**Alternatives considered:** Live inference in every PR (slow and nondeterministic);
oracle-only CI (cannot detect model-output handling regressions); captured replay
(chosen).

**Why this path:** It exercises the real pipeline on fixed external outputs while
preserving a separate opt-in live evaluation.

**Trade-offs / risks:** Replay cannot measure new model versions, changed external
data or inference speed. Zero replay latency is a cache artifact, not a benchmark.
Gold-label gaps remain; the historical live report was not overwritten.

**Evidence:** `backend/evals/recorded.py`, `evals/fixtures/geocode.json`,
`evals/results/recorded-baseline.json`, `tests/test_eval_metrics.py`.

**AI concepts demonstrated:** Captured-response regression testing separates
pipeline changes from changes in stochastic or external providers.

**Interview talking point:** "My CI tests recorded model behavior, not an oracle
that returns the expected answer. Missing evidence is a failure, never a live fallback."

**Likely follow-up questions:**
1. What drop is allowed? - None, apart from numeric comparison tolerance.
2. Is this a fresh quality benchmark? - No; new model quality requires a live run.

**Next steps:** Wire the gate into CI alongside tests, build and secret scanning.

---

## [2026-12-01] Pivot: Slow local inference timeout

**What was done:** Added positive, finite `LLM_TIMEOUT_SECONDS` configuration to
both text and vision factories. Kept the existing 120-second default and used
600 seconds explicitly for the native app and real-provider check.

**Why (problem / goal):** The first isolated live walkthrough failed because
Ollama was stopped. After starting the already installed model server, two sources
still failed. Server logs showed both requests canceled at exactly two minutes;
the successful source took 100 seconds.

**Expected output:** Slow local inference can finish without removing timeouts,
changing models, or weakening the three-source workflow assertion.

**Actual outcome:** Both factory regressions failed with 120 instead of the
configured 600, then passed after wiring the setting. The default backend suite
passed (168 tests, 3 opt-in skips); live rerun is recorded in the final verification
entry. No models or machine-wide tools were installed.

**Alternatives considered:** Remove timeouts (unbounded waits); shrink the test
input (avoids the real workflow); configure the existing transport timeout (chosen).

**Why this path:** A hardware-dependent inference duration should be configurable
without changing default behavior or weakening schema checks.

**Trade-offs / risks:** This is a per-request network timeout, not a whole-import
deadline. Multiple sources or repair attempts can take longer in total.

**Evidence:** `tests/test_llm_provider.py`, `app/config.py`,
`app/providers/factory.py`; isolated live failures and local provider timings.

**AI concepts demonstrated:** Local inference latency is an operational constraint,
distinct from schema validity or model quality.

**Interview talking point:** "I traced partial failures to a fixed client timeout
instead of changing the test or blaming extraction quality."

**Likely follow-up questions:**
1. Did the default timeout increase for everyone? - No; it remains 120 seconds.
2. Is an import now guaranteed to finish? - No; external availability and model
   quality can still fail, and failures remain visible.

**Next steps:** Finish the real-provider walkthrough and document its outcome.

---

## [2026-12-01] Task 14b: Browser smoke and demo

**What was done:** Added a Playwright smoke test using installed Chrome, disposable
browser state, an in-memory FastAPI fixture and production UI preview. Persisted
a 9.8-second, 1440x1000 WebM walkthrough with live OSM tiles and explicitly
synthetic model/geocoder/router outputs.

**Why (problem / goal):** Make the showcase reproducible and verify interactions
that separate component tests cannot prove.

**Expected output:** Inspect the EUR 690 sample; create a fresh trip; import three
sources into five stops; rank 24 orders; switch transport; add/edit bookings and
expenses; inspect history; render without overflow at four viewport widths.

**Actual outcome:** The browser flow passed, including recording. Widths
320/768/1024/1440 showed no horizontal overflow or console warnings/errors.
Desktop/mobile screenshots were inspected. Video playback metadata was verified
in real Chrome. All 34 frontend tests, lint, build and dependency audit passed.

**Alternatives considered:** Reuse the user's live database (unsafe); mock every
HTTP request (misses API integration); isolated real API with fake providers
(chosen).

**Why this path:** Browser evidence should be repeatable without paid models,
network routing or changes to existing trips. Fixtures clearly identify themselves.

**Trade-offs / risks:** This does not establish real-model quality or complete
accessibility compliance. It tests a new trip because repeated imports append.
Default map tiles are fixtures; the demo explicitly enabled live tiles.

**Evidence:** `frontend/e2e/trip-flow.spec.ts`, `frontend/playwright.config.ts`,
`backend/tests/browser_app.py`, `docs/demo.webm`.

**Failures and pivots:** A second Vite dev server encountered the project command
lock; production preview avoided the conflict without bypassing the lock.
Recording required FFmpeg; the user approved a session-local download. That build
lacked the null output muxer, so actual Chrome playback replaced that decoder
probe. Temporary API/preview servers stopped after the test; no user profile was used.

**AI concepts demonstrated:** Separate deterministic product-flow evidence from
real-provider evaluation instead of presenting mocked output as model accuracy.

**Interview talking point:** "The short demo is executable evidence of the UI/API
workflow, and its synthetic boundaries are explicit."

**Likely follow-up questions:**
1. Does it install Chrome or a model? - No; existing Chrome is required.
2. Are approximate routes disguised as live routing? - No; the UI labels estimates.

**Next steps:** Publish quickstart and architecture documentation with verification
limits, then run hosted checks when remote publication is authorized.

---

## [2026-12-01] Task 14c: CI and container checks

**What was done:** Added repository-root GitHub Actions for backend lint/format/
types/tests, recorded eval, frontend lint/tests/build/audit/browser flow, a fresh
Compose/PostgreSQL seed/cascade check and full-history Gitleaks. Hardened image
contexts against copying local secrets/data, added API readiness and loopback
bindings, included eval files in the API image and aligned Node with the frontend.

**Why (problem / goal):** Make the verified commands repeatable for future changes
and expose platform-specific gaps instead of equating SQLite with PostgreSQL.

**Expected output:** PRs and master pushes run independent quality gates without
model downloads or live-provider calls. The Compose job owns its disposable volumes.

**Actual outcome:** Actionlint accepted the workflow; local backend/frontend
gates and replay passed. Npm audit reported zero vulnerabilities. Full-history and
staged-change Gitleaks scans found no leaks. Hosted execution, Docker/Postgres and
branch protection are not yet verified/configured.

**Alternatives considered:** Only native unit tests (misses container/migration
differences); install Docker on this machine (user declined); provide an isolated
CI check and retain the local verification gap (chosen).

**Why this path:** Read-only tokens, pinned action commits and opt-in external
tests keep default checks deterministic and suitable for untrusted PRs.

**Trade-offs / risks:** Writing YAML does not prove CI green or enforce branch
protection. Container dependency resolution still needs its first hosted run.
The Compose smoke must only run on a fresh development stack, not user data.

**Evidence:** `.github/workflows/trip-hub-ci.yml`,
`backend/tests/test_compose_smoke.py`, Dockerfiles, `.dockerignore` files.
Actionlint and Gitleaks were checksum-verified session-local tools, not system installs.

**AI concepts demonstrated:** Continuous regression evaluation complements normal
software checks; model-quality evidence is a separate gate.

**Interview talking point:** "I automated the checks I could reproduce, and added
a real PostgreSQL gate rather than claiming SQLite tests prove database parity."

**Likely follow-up questions:**
1. Is merge protection enabled? - Not by a workflow file; it requires repository settings.
2. Does CI call a model? - No; captured replay is the default quality evidence.

**Next steps:** Run the workflow after authorized publication and review the
container evidence before closing the release checkpoint.

---

## [2026-12-01] Pivot: Browser fixture transaction isolation

**What was done:** A clean-checkout browser run exposed a race in the isolated
test server. Added an async lock around its database dependency and a browser
regression that concurrently creates six trips, verifies each persists and deletes
only those probes before the walkthrough.

**Why (problem / goal):** SQLite `StaticPool` reuses one connection. Overlapping
sessions can roll back another session's pending write when a reader closes.
The UI received a created trip that subsequent API calls could not find.

**Expected output:** Concurrent fixture requests preserve committed data, without
touching production database behavior or slowing the browser to conceal the race.

**Actual outcome:** A direct transaction probe reproduced the lost trip. After
the fixture-only lock, the concurrency regression and complete browser flow passed
without retries or slow motion. Lint, types and the build passed. Clean-checkout
reverification is included in the final verification entry.

**Alternatives considered:** Retry the browser test (hides the defect); add sleeps
(timing dependent); serialize access to the shared test connection (chosen).

**Why this path:** This fixture has one in-memory connection and no external
provider waits. An async dependency lock preserves its isolation without blocking
the event loop or requiring another database.

**Trade-offs / risks:** The fixture intentionally serializes transactions and is
not a PostgreSQL concurrency test. Production sessions are unchanged.

**Evidence:** `backend/tests/browser_app.py`,
`frontend/e2e/trip-flow.spec.ts`; clean-checkout failure and minimal transaction probe.

**AI concepts demonstrated:** None added; reliable test infrastructure prevents
misattributing a fixture failure to model quality or application state.

**Interview talking point:** "A clean checkout found a race that my slower recording
missed. I fixed transaction isolation instead of adding retries."

**Likely follow-up questions:**
1. Is the real API serialized too? - No; this dependency exists only in the test server.
2. Why an async lock? - Waiting requests yield rather than occupying all worker threads.

**Next steps:** Repeat the clean-checkout browser check with this fix.

---

## [2026-12-01] Completion-pass verification and handoff

**What was done:** Completed README, architecture/evidence notes, recorded demo,
task reconciliation and a concise handoff. Added the opt-in synthetic real-provider
walkthrough. Backed up the existing SQLite database, applied migrations 0007/0008,
and restarted the normal API with current code while preserving the UI and model server.

**Why (problem / goal):** Finish the approved completion pass with reproducible
evidence, a usable local app and an honest account of unfinished requirements.

**Expected output:** A clean native checkout works from the README; model import,
map data, route selection, bookings, expenses and history work together; the user's
existing records survive the upgrade.

**Actual outcome:** The real-provider workflow passed in 538.38 seconds with an
explicit 600-second model timeout: three source extractions, five expected Paris
locations within 500 m, 24 ranked orders/top three, each selected transport order,
unchanged itinerary, two bookings, EUR 690 and one persisted run.
The normal API health and every existing trip's runs endpoint respond; UI 5173 is
reachable. All old trip/place/run/booking/expense column values were compared
against the consistent SQLite backup and preserved; database integrity and
migration 0008 were verified.

A fresh local clone at `440723d` installed its own dependencies, migrated and
seeded EUR 690, served a healthy API, and passed 168 backend tests / 2 opt-in skips,
34 frontend tests, lint/format/types/build and recorded replay. The browser
fixture race found there was fixed in `1ff5fc2`; its clean-checkout browser rerun
passed, including concurrent creates and all responsive checks. The main tree's
suite includes the additional opt-in live workflow (168 passed / 3 skips).
An independent review found no significant issues in the initial completion
changes; subsequent timeout/fixture fixes received focused regression and
implementation review. A geocode mutation was caught and fully restored.

**Alternatives considered:** Declare everything complete because unit tests pass
(misleading); install unavailable tools/models anyway (against the user's limits);
verify natively and retain explicit external and spec gaps (chosen).

**Why this path:** Evidence distinguishes product behavior, live model quality,
test fixtures, deployment verification and human acceptance instead of conflating them.

**Trade-offs / risks:** Docker/PostgreSQL and hosted CI have not run here. Live
vision and human review remain open; route-provider failures can still use labeled
estimates. Original-spec stored prompts/per-stage traces and dedupe against
already saved places are not implemented. The new-trip walkthrough does not prove
the populated-seed-trip import criterion. No gold labels or acceptance targets
were weakened, no machine-wide tools/models were installed, and nothing was pushed.

**Evidence:** `README.md`, `docs/architecture.md`, `docs/demo.webm`,
`backend/tests/test_live_workflow.py`, `tasks/todo.md`, `docs/HANDOFF.md`.
Native logs, screenshots and secret-scan reports are local session artifacts;
the private database backup must never be committed.

**AI concepts demonstrated:** Separate repeatable captured-response evaluation
from live inference and from deterministic product-flow tests.

**Interview talking point:** "I can show the running product, reproduce its tests
from a clean checkout, and explain precisely which deployment and spec claims
I cannot yet make."

**Likely follow-up questions:**
1. Is this production-ready? - No; it is a local showcase without authentication
   and with explicit external/human gates.
2. Is every original success criterion met? - No; the task list names the two
   remaining code gaps and outstanding platform/review checks.
3. Was user data replaced by the demo? - No; initialization preserved existing
   trips and migration preserved their original values.

**Next steps:** Human review, resolve the documented import/trace semantics,
then authorized publication and hosted Compose/CI verification. Do not equate
implemented showcase deliverables with a completed release checkpoint.

---

## [2026-12-01] Human review and sample preparation

**Skills used:** Invoked `context-engineering`, `incremental-implementation`,
`debugging-and-error-recovery`, `documentation-and-adrs` and
`git-workflow-and-versioning`.

**What was done:** Began the requested guided human review. The user could not
find the sample; the live API returned no trips and the native database already
had its one-time initialization marker. The user explicitly approved adding a
fictional review trip with five stops, two bookings and EUR 690.

**Why this path:** Reused the existing sample generator in an in-memory database,
then inserted only its trip/place/booking/expense data into the native database.
Resetting initialization or replacing the database would violate data preservation.
A consistent private SQLite backup was created and passed its integrity check.

**Actual outcome:** The first insert reused trip ID 1, exposing pre-existing orphan
places through the sample's API. Moved only the newly inserted sample records to
unused trip ID 2. Compared all pre-existing trip/place/run/booking/expense rows
and the initialization marker against the backup; they were unchanged. The live
API then returned exactly the five expected Paris stops with matching coordinates
and days, two bookings, and EUR 690 (transport 180, lodging 420, activities 50,
food 40). No model run was fabricated; no application code or schema changed.

**Human feedback:** The user passed the five sample places, map pins and responsive
layout ("all looks good"), route ranking/selection/reset, and booking details and
expense presentation ("all good"). The user accepts the disclosed evaluation
limitations for a local demo only; full gold-label/location review remains open.
Although the video form's selected option said pass, the accompanying feedback
said it could not be played and could be skipped. Recorded video review as
deferred, not passed.

**Trade-offs / risks:** These passes cover the inspected sample UI, not imports,
model quality, video playback, deployment or release readiness.
The underlying orphan/deletion/ID-reuse issue remains unresolved; the history of
the orphan records has not been established. Preserve them until a recovery
decision is made. No gold labels were edited, and nothing was committed or pushed.

**Evidence:** Running API trip 2 and its places/bookings/expense-summary endpoints;
`app/seed.py`; private session backup `files\trip-hub-dev-before-human-review.db`
in session `676515a4-be24-4286-a122-81c0e148a00a` (never commit).

**Next steps:** Investigate the tracked native data-integrity issue before further
create/delete walkthroughs, then resolve import/trace semantics. Full gold/location
review, video playback review and release sign-off remain open.

---

## [2026-12-01] Native SQLite integrity safeguards

**Skills used:** Invoked `test-driven-development`, `source-driven-development`,
`security-and-hardening`, `deprecation-and-migration` and `code-review-and-quality`.
Reused the already loaded `incremental-implementation`,
`debugging-and-error-recovery`, `git-workflow-and-versioning` and
`documentation-and-adrs` for the execution, debugging and handoff.

**What was done:** Reproduced both missing deletion cascades and stale-place
inheritance in isolated API tests. SQLite connections did not enable foreign keys,
so declared cascades were ignored; default integer IDs could then be reused.
The user explicitly approved the full safeguard, backed-up local migration and
API restart while preserving existing orphan records.

**Why this path:** Application connections and relational API/browser/seed fixtures
now share an engine-scoped foreign-key hook. Migration 0009 rebuilds only SQLite's
trips table with AUTOINCREMENT and reserves IDs above every existing trip or child
reference. PostgreSQL schema behavior is unchanged. Alembic deliberately retains
its separate FK-off connection for the parent-table copy, now in an explicit
transaction: an injected failure after the table drop otherwise left a temporary
table behind. No automatic orphan deletion, reassignment or guessed trip recovery.

**Actual outcome:** Seven regression cases failed before their respective fixes.
The full backend suite passed: 175 tests, 3 opt-in skips; ruff check,
ruff format --check and mypy passed. Existing route-boundary fixtures now create
real alternate parent trips instead of orphan rows; their assertions are unchanged.
`npm run test:e2e` passed the isolated Chrome workflow with foreign keys enforced.
The existing Starlette/httpx deprecation warning remains.

A private-copy rehearsal and the live upgrade both preserved every existing row
in all eight application tables and the same 11 legacy foreign-key violations.
SQLite integrity checks passed; migration is 0009. The API was restarted on port
8000 with the existing local model settings (600-second timeout and zero API token
rates); health, all five expected sample places, two bookings and EUR 690 passed.
UI 5173 remains reachable. The private pre-migration backup is
`files\trip-hub-dev-before-0009.db` in session
`676515a4-be24-4286-a122-81c0e148a00a`; never commit it.

**Review:** Direct review covered ownership boundaries, child-row preservation,
transaction rollback, the empty-parent-table migration path and downgrade/re-upgrade.
An inverted SQLite enforcement condition failed its native-connection regression;
the original source was restored with a matching SHA-256 hash. No significant
remaining implementation issue was found. Rehearsal and mutation scratch files
were removed; no dependencies, gold labels or CI configuration changed.

**Trade-offs / risks:** AUTOINCREMENT has modest write overhead and does not
reconstruct historical IDs with no surviving references. Downgrading below 0009
removes the non-reuse guarantee. Existing orphan records remain inaccessible,
unchanged and awaiting a separate recovery decision. Docker/PostgreSQL runtime
verification and all previously open release gates remain open. No commit or push.

**Sources:** SQLAlchemy 2.1 / Alembic installed versions were checked before implementation.
Connection pragma pattern:
https://docs.sqlalchemy.org/en/21/dialects/sqlite.html#foreign-key-support ;
SQLite ID/sequence semantics: https://www.sqlite.org/autoinc.html ;
parent-table copy constraints:
https://alembic.sqlalchemy.org/en/latest/batch.html#dealing-with-referencing-foreign-keys .

**Evidence:** `app/db.py`, `app/models/trip.py`, `alembic/env.py`,
`alembic/versions/0009_sqlite_trip_ids.py`, `tests/test_trips.py`,
`tests/test_sqlite_integrity.py`; backend commands `pytest -q`,
`ruff check .`, `ruff format --check .`, `mypy .`; frontend `npm run test:e2e`.

**Next steps:** Define retention/import semantics for stored traces and dedupe
against saved places before implementing those remaining original-spec gaps.
Keep orphan recovery and human/external release gates explicitly open.

---

## [2026-12-01] Journal skill tracking

**Skills used:** Reused `documentation-and-adrs` and `git-workflow-and-versioning`.

**What was done:** At the user's request, added a per-entry skill-usage convention
and backfilled the two preceding entries from this session's known usage.

**Decision / scope:** This convention applies only to this repository. Distinguish
newly invoked skills from reused session context; older entries remain unchanged
because their skill usage has not been verified. The handoff records the rule for
future sessions.

---

## [2026-12-01] Publication preparation

**Skills used:** Reused `git-workflow-and-versioning`, `security-and-hardening`,
`code-review-and-quality` and `documentation-and-adrs`.

**Authorization:** The user requested commit/push to `origin/master`, correcting
the preceding `origin/main` request. Confirmed the repository is
`BengChee/AI-learning`, the current/default branch is `master`, and a fresh fetch
showed zero remote-only commits and 22 local-only commits before this session's
new commits. Publication does not imply release sign-off.

**What was done:** Reviewed the pending/outgoing scope and existing verification
evidence. The full Git history (41 commits) and staged implementation passed
Gitleaks with no findings. The scanner was the CI-pinned 8.30.1 release, downloaded
only into session storage and verified against its official SHA-256 checksum;
no machine-wide installation or repository dependency was added.

**Checkpoint:** `c8650bc` commits the SQLite integrity fix, regression tests and
native-upgrade guidance. A separate documentation commit records the human-review
outcomes, skill-tracking convention and updated handoff. Both use the Copilot
co-author trailer. Private databases, backups, caches and scanner reports stay
outside Git. The unchanged implementation's evidence remains 175 backend tests
passed / 3 opt-in skips, clean lint/format/types and the isolated browser pass.

**Next step / limits:** Push normally to `origin/master`, verify the remote SHA
and inspect Actions. Do not force-push, create `main`, or report hosted CI and
Compose as passed before their runs finish.

---

## [2026-12-01] Publication verification and compact handoff

**Skills used:** User-invoked `perform-compact`; reused `context-engineering`,
`documentation-and-adrs` and `git-workflow-and-versioning`. Attempted
`project-journal`, but it is unavailable in the installed skill registry; followed
this journal's existing format manually instead of claiming the skill ran.

**Actual outcome:** The worktree was clean before this handoff update. Local HEAD
and remote `origin/master` both match `3a852c1`; implementation commit `c8650bc`
and the earlier local commits were published. Hosted run
[46483495432](https://github.com/BengChee/AI-learning/actions/runs/46483495432)
completed successfully: backend, frontend, Compose/PostgreSQL and secrets jobs
all passed, including container seed/cascade smoke and container quality checks.
Updated the corresponding task gates without claiming branch protection or human
release approval.

**Handoff:** Condensed `docs/HANDOFF.md` for a fresh session. Only handoff, journal
and task-status documentation changed; these updates remain uncommitted. No new
implementation, service changes, commit or push were performed during compaction.

**Next step:** Agree on saved-place deduplication semantics before implementing
that gap, then define stored-trace retention. Orphan recovery, full gold/location
review, skipped video review, live vision and branch protection remain open.

---

## [2026-12-02] Spec-gap tickets and reusable same-place matching (#2)

**Skills used:** User-invoked `coding-standards` (added to `.github/skills` from
ECC, MIT), `mattpocock-skills:to-tickets` and `tdd`. Followed repository rules
from `copilot-instructions.md` manually.

**Decisions (user-approved):** Saved place wins on re-import (keeps ID, name,
location, status and resolution; provenance appended; day conflicts flagged).
Run traces store full prompts and raw replies, are on by default with an env
toggle, and are deleted with their run/trip or manually; no automatic limit.
Trace migration approved. Seams for #2 and #6 agreed before testing.

**Actual outcome:** Published parent #1 and tickets #2-#9 with native
sub-issue and blocked-by links and the new `ready-for-agent` label. Completed
#2 as a pure prefactor: `PlaceDescription`, `classify_pair`, `adjudicate` and
`is_same_place` now hold the same-place rules; `merge_places` uses them with an
identical adjudication prompt. Backend 175 passed / 3 opt-in skips;
ruff/format/mypy clean; recorded eval unchanged (F1 .97, geo .87, merge .92,
schema 1.00). No new tests by agreement (refactor only).

**Next step:** Review #2, then #6 (extract-stage traces) regression-first. No
commit or push without approval.

---

## [2026-12-02] Extract-stage run traces (#6)

**Skills used:** Continued the user-invoked `tdd` and `coding-standards` from
this session; ticket from `mattpocock-skills:to-tickets`. Repository rules
(regression first, backed-up migration, journal) followed manually.

**What was done:** Pushed #2 (`35de8e4`; #2 closed). For #6, `StructuredLLM`
now records an `LLMCallTrace` (first prompt messages plus every reply and its
validation/transport error) on success and on `LLMError`. Imports write one
`run_trace_steps` row per source (stage, subject, status, error, prompt,
attempts, parsed output, usage) when `STORE_RUN_TRACES` is true (default);
`import_runs.trace_status` is `captured`, `disabled` or `unavailable` (older
runs). New `GET /trips/{id}/runs/{run_id}/trace`; Runs page has **Show trace**.
Migration 0010 adds the table (cascade from runs) and column.

**Tests:** Regression-first API test failed before implementation; failed source,
capture disabled, cross-trip 404 and trip-delete cascade tests added. The 0009
SQLite integrity tests used current ORM models at revision 0008, so they now
snapshot reflected tables and compare pre-existing columns; guarantees unchanged.
Two Vitest cases cover trace display and missing-trace messages.

**Actual outcome:** Backend 179 passed / 3 opt-in skips; ruff/format/mypy
clean. Frontend 36 passed; lint/build clean. Rehearsal on a copy of `dev.db`
(upgrade, downgrade to 0009, re-upgrade) preserved all counts. Live: API
stopped, private backup `files\trip-hub-dev-before-0010.db` in session
`32f295dc-75fa-4647-928d-04588e3e6c44` (never commit), upgraded to 0010 with all
rows and the same 11 legacy FK violations preserved; API restarted on 8000
(600-second timeout, zero rates). Sample trip 2: 5 places, 2 bookings, EUR 690.

**Limits:** Retry correction messages are not stored verbatim (derivable from
the error). Pasted text is stored in traces; reply cache remains separate.
PostgreSQL cascade relies on hosted CI.

**Next step:** Review #6, then #3 (saved-place re-import) and #7 (geocode and
merge traces). Uncommitted.

## [2026-12-02] Re-imported places join saved places (#3)

**Skills used:** Continued the user-invoked `tdd` and `coding-standards`;
ticket from `mattpocock-skills:to-tickets`. Repository rules (regression first,
journal) followed manually.

**What was done:** Pushed #6 (`798b2a0`). For #3, the import endpoint compares
each merged place with the trip's saved places using the shared
`classify_pair`; a `same` verdict joins the saved place (saved ID, name,
location, status and resolution kept; new provenance appended) instead of adding
a row. Response places carry `outcome: "new" | "existing"`. The Import page
replaces matched places by ID instead of appending them, labels them
**Already in trip** and reports "N new, M already in trip". Borderline pairs stay
new until #4. No schema change.

**Tests:** Seams agreed with the user: import API pytest and Import screen
Vitest. Red first: rejoin, kept user resolution, and no cross-trip matching
(backend); no duplicate row plus label (frontend, reproduced the duplicate).
Existing Import fixture now includes `outcome`.

**Actual outcome:** Backend 182 passed / 3 opt-in skips; ruff/format/mypy
clean; recorded eval unchanged (F1 .97, geo .87, merge .92, schema 1.00).
Frontend 37 passed; lint/build clean.

**Limits:** `places_count` still counts new and matched places together (#5).
Saved places have no city, so unlocated comparison is name-only.

**Next step:** #7 geocode/merge traces, then #8.

## [2026-12-02] Geocode and merge stages in run traces (#7)

**Skills used:** Continued the user-invoked `tdd` and `coding-standards`;
ticket from `mattpocock-skills:to-tickets`. Repository rules (regression first,
journal) followed manually.

**What was done:** Pushed #3 (`45e5cad`; #3 closed; API restarted on 8000 with
the new code, sample trip 2 still 5 places / EUR 690). For #7, `GeocodedPlace`
records the geocoder query; `adjudicate` returns the reason, error and LLM call
trace; `merge_places` keeps each borderline pair as an `Adjudication`. Imports
store steps in pipeline order: each source's extract step, its geocode steps
(subject `source: place`; output query, outcome, reason, chosen, candidates),
then merge steps (subject `A vs B`; prompt, replies, verdict, usage; status
`failed` with the error when the model call fails). The trace view shows a
one-line summary for geocode and merge steps and hides empty prompt/reply
sections. No schema change (geocode outcome lives in step output because step
status stays `ok`/`failed`).

**Tests:** Seams agreed with the user (trace endpoint pytest; RunTrace Vitest).
Red first: geocode step per place, merge adjudication step, trace view stage
summaries. The pipeline-order + failed-adjudication test passed on first run
because ordering came with the step builder. The extract-trace test now selects
extract steps instead of assuming a single step.

**Actual outcome:** Backend 185 passed / 3 opt-in skips; ruff/format/mypy
clean; recorded eval unchanged (F1 .97, geo .87, merge .92, schema 1.00).
Frontend 38 passed; lint/build clean.

**Limits:** Saved-place adjudication (#4) is not yet traced because it does not
exist yet; #4 should add its steps. Geocoder HTTP responses are not stored
verbatim, only the candidates it returned.

**Next step:** #8 trace deletion.

## [2026-12-02] Manual per-run trace deletion (#8)

**Skills used:** Continued the user-invoked `tdd` and `coding-standards`;
ticket from `mattpocock-skills:to-tickets`. Repository rules (regression first,
journal) followed manually.

**What was done:** Pushed #7 (`b9d7923`; #7 closed; API restarted). Added
`DELETE /trips/{id}/runs/{run_id}/trace`: removes the run's trace steps, marks a
`captured` trace `deleted` (disabled/unavailable statuses are kept so their
explanation stays accurate) and keeps the run row; other trips' runs return 404.
The trace panel has **Delete trace** with an inline confirmation ("cannot be
undone", **Yes, delete trace** / **Cancel**) and then shows the existing
"trace was deleted" message. `.env.example`, README and architecture document
deletion, the capture toggle and that the reply cache is separate. No automatic
retention limit, as agreed.

**Tests:** Seams agreed with the user. Red first: API test (404 cross-trip,
204, status `deleted`, steps gone, run kept) and Runs Vitest (Cancel sends
nothing; confirm sends DELETE; message shown; run kept).

**Actual outcome:** Backend 186 passed / 3 opt-in skips; ruff/format/mypy
clean. Frontend 39 passed; lint/build clean.

**Limits:** No undo. A failed delete shows an inline alert and keeps the trace.

**Next step:** Agree #4 seams (borderline saved-place adjudication and day
conflicts), then #5.

## [2026-12-02] Borderline saved-place matches and day conflicts (#4)

**Skills used:** Continued the user-invoked `tdd` and `coding-standards`;
ticket from `mattpocock-skills:to-tickets`. Repository rules (regression first,
journal) followed manually.

**What was done:** Pushed #8 (`55178f3`; #8 closed; API restarted). Seams for #4
and #5 agreed; for #5 the user chose nullable counts so existing runs show "not
recorded". For #4, `_find_saved_match` returns a `SavedMatch`: a clear match
joins; otherwise the first borderline saved pair goes to `adjudicate` (same
joins; different or a failed call adds a new place). Adjudication usage is added
to the run's calls, tokens, latency and cost; each question is traced as a
merge step with subject "Saved place A vs B". Joining a saved place with a dated
mention on another day sets `day_conflict` without changing the saved day.

**Tests:** Red first: borderline same joins and counts the call (2 calls, 30
tokens); day conflict keeps the saved day; saved-place question in the trace.
Guard tests passed on first run because the behaviour already held: different
or failed adjudication adds a new place (parametrised), and the Import page
shows the day-conflict notice on a re-imported place.

**Actual outcome:** Backend 191 passed / 3 opt-in skips; ruff/format/mypy
clean; recorded eval unchanged (F1 .97, geo .87, merge .92, schema 1.00).
Frontend 40 passed; lint/build clean.

**Limits:** Only the first borderline saved place is asked, mirroring the
within-import merge rule. Saved places lack city/country, so the prompt shows
`?` for them. Real-model adjudication quality on saved pairs is not measured.

**Next step:** #5 counts with migration 0011 (backup and rehearsal first).

## [2026-12-02] New vs matched place counts per run (#5)

**Skills used:** Continued the user-invoked `tdd` and `coding-standards`;
ticket from `mattpocock-skills:to-tickets`. Repository rules (regression first,
backed-up migration, journal) followed manually.

**What was done:** Pushed #4 (`7a505c0`; #4 closed). Migration 0011 adds
nullable `import_runs.new_places_count` and `matched_places_count`; the import
fills them (`places_count` stays the total). Earlier runs stay null by the
user's choice, and the Runs page shows "N new, M already in trip" or "New vs
already in trip not recorded".

**Tests:** Seams agreed. Red first: import/run-history API test (2 total, 1 new,
1 matched; first run 1/0) and Runs Vitest. The migration test (row inserted at
0010, readable at head with null split, survives downgrade/re-upgrade) passed on
first run because the migration was written with the model change.

**Actual outcome:** Backend 193 passed / 3 opt-in skips; ruff/format/mypy
clean; recorded eval unchanged. Frontend 41 passed; lint/build clean. Native:
API stopped; private backup `files\trip-hub-dev-before-0011.db` in session
`32f295dc-75fa-4647-928d-04588e3e6c44` (never commit); rehearsal copy
upgraded, downgraded and re-upgraded with identical table counts (5 runs, 11
places, 1 trip, ...) and the same 11 legacy FK violations; real `dev.db`
upgraded to 0011 with the same counts; API restarted (600-second timeout, zero
rates). Sample trip 2: 5 places, EUR 690.

**Limits:** PostgreSQL migration relies on hosted CI.

**Next step:** #9 end-to-end verification on the sample trip and docs.

## [2026-12-02] Sample-trip re-import verification (#9)

**Skills used:** Continued the user-invoked `tdd` and `coding-standards`;
ticket from `mattpocock-skills:to-tickets`. Repository rules (preserve user
data, journal) followed manually.

**What was done:** Pushed #5 (`7383b0b`; #5 closed). Added an API regression
test: seed the sample trip, re-import "Tour Eiffel / Louvre Museum /
Sainte-Chapelle" with a fake model that answers per pair. Expect 2 matched, 1
new, the original 5 stops unchanged, 2 bookings, EUR 690, and extract, geocode
and merge trace steps. The first version used a fake that said "same" to every
question, so Sainte-Chapelle (about 0.4 km from Notre-Dame, a borderline pair)
joined Notre-Dame. That was a fake artefact, so the fake now answers per pair.
Live check: to avoid changing the approved sample, a copy of `dev.db` was served
on port 8012 with real Ollama `qwen2.5:7b-instruct` and Nominatim. Two sources
were imported into trip 2 in 268 s. Result: 5 returned places (4 existing, 1
new: Sainte-Chapelle); 6 stored places; bookings 2; EUR 690; 6 LLM calls,
2802 tokens. The trace had 2 extract, 7 geocode and 4 merge steps, including
"Saved place Notre-Dame Cathedral vs Sainte-Chapelle", which the real model
judged different. The copy and its cache were deleted; the result JSON stays
private in session files.
SPEC, README, todo and handoff now mark both gaps closed, with their limits.

**Actual outcome:** Backend 194 passed / 3 opt-in skips; ruff/format/mypy
clean; recorded eval unchanged. Frontend 41 passed; lint/build clean. Native
`dev.db` and sample were not modified by #9.

**Limits:** One live run; saved-pair adjudication is not in the eval. Parent #1
is left for the user to close.

**Next step:** User review of #1.
