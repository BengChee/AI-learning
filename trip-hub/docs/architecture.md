# Architecture and demo

```mermaid
flowchart LR
    UI["React / Vite / TypeScript"] --> API["FastAPI: default-user scoped APIs"]
    API --> DB[("PostgreSQL / native SQLite")]
    API --> IMPORT["Extract -> geocode -> merge"]
    IMPORT --> LLM["StructuredLLM: schema + bounded retry"]
    LLM --> CACHE["Text response cache"]
    CACHE --> MODEL["OpenAI-compatible endpoint / Ollama"]
    IMPORT --> GEO["Cached, rate-limited Nominatim"]
    API --> RANK["Exhaustive fixed-start ranking"]
    RANK --> ROUTER["Cached ORS or OSRM; labeled fallback"]
    API --> BOOKINGS["Text / PDF / validated image"]
    BOOKINGS --> LLM
    BOOKINGS --> VISION["Uncached vision model"]
    API --> TOTALS["Bookings + manual expenses + static FX"]
    API --> RUNS["Paginated import metadata + cost estimate"]
    SEED["One-time synthetic sample"] --> DB
    EVAL["Offline captured-response eval"] --> IMPORT
```

## Boundaries and decisions

| Boundary | Decision and reason |
|---|---|
| UI state | Lift route selection and booking invalidation into the trip page. Selection is temporary; abort/ignore superseded requests. Expense drafts survive refresh. |
| HTTP | Typed request/response schemas, ordered-ID validation, ownership checks and explicit failures. Default-user scoping is not authentication. |
| Model output | Pydantic validation and at most two repair retries. Model text never becomes executable code or SQL. |
| Location | Country/region and neighbouring stops qualify searches. Incompatible remote results remain reviewable; importance is not certainty. |
| Routing | Reuse directed pair costs; exhaustive search is practical at eight stops. No LLM guesses the optimal order. |
| Persistence | Alembic migrations; sample initialization marker survives trip deletion. New cost values are nullable to preserve unknown history. |
| Cost | Explicit operator-provided token prices. Failed-source usage may be incomplete, so no fabricated total. |
| Images | Pillow validates/normalizes bytes in a worker thread. Pixel-only PNG strips metadata; no disk-response cache. |
| Tests | Fast SQLite/provider-fake units; real browser + API fixture flow; separate opt-in real-provider and Compose/Postgres checks. |

Tables: `trips`, `places`, `import_runs`, `bookings`, `expenses`, `seed_state`
are default-user scoped. `geocode_cache` and `route_cache` hold reusable public
provider results. Deleting a trip cascades its places, runs, bookings and expenses
in PostgreSQL; CI checks this on a newly started stack.

No background job queue, auth, live FX or transit timetable engine is implied.
The run page exposes stored metadata plus a per-run trace table
(`run_trace_steps`, cascaded from `import_runs`) holding extract prompts, raw
replies, validation errors and parsed output, then geocode steps (query, outcome,
chosen and candidate locations; no model call) and merge adjudication steps
(prompt, replies, verdict or error), stored in pipeline order.
`DELETE /trips/{id}/runs/{run_id}/trace` removes one run's steps and marks a
captured trace `deleted`; the run row is kept. Imports also match against the trip's saved places: an obvious
duplicate (`classify_pair == "same"`) joins the saved place (saved fields win;
provenance appended; response `outcome: "existing"`); the first borderline
saved pair is adjudicated (usage counts toward the run; traced as a "Saved place"
merge step; failure means no match). A new mention on another day sets
`day_conflict` and keeps the saved day. `import_runs.new_places_count` and
`matched_places_count` (migration 0011) split `places_count`; they are null for
earlier runs because the split was never recorded.

## Demo and live checks

[Demo video](demo.webm): generated from
`frontend\e2e\trip-flow.spec.ts`, real UI/API and synthetic provider outputs.
The model is visibly named **browser-fixture (not a live model)**, routing uses
labeled straight-line estimates, and the sample is fictional. It is not evidence
of real-model accuracy.

To reproduce a recording in PowerShell, from `trip-hub\frontend`:

```powershell
$env:TRIPHUB_PYTHON = (Resolve-Path ..\backend\.venv\Scripts\python.exe).Path
# Optional recorder download; keep it project-local, not a machine-wide install.
$env:PLAYWRIGHT_BROWSERS_PATH = (Join-Path $PWD ".cache\playwright")
npx playwright install ffmpeg
$env:RECORD_DEMO = "1"
$env:LIVE_TILES = "1"  # optional public OSM tile requests; omit for offline fixtures
npm run test:e2e
```

The output directory is `frontend\test-results`; videos finalize when the browser
context closes. The runner stops its own API/preview servers. It refuses to reuse
an occupied test port and leaves the normal app on 5173/8000 alone.

For a real-provider walkthrough on synthetic data, from `trip-hub\backend` with
the configured Ollama already running:

```powershell
$env:RUN_LIVE_WORKFLOW = "1"
$env:LLM_TIMEOUT_SECONDS = "600"
.\.venv\Scripts\pytest -q tests\test_live_workflow.py
Remove-Item Env:\RUN_LIVE_WORKFLOW
```

This calls the configured model, Nominatim and routing service. It creates only
an isolated test database and temporary response cache. It may take minutes and
can fail on provider unavailability or model quality; never run it silently in CI.

For the real Compose/Postgres check on a **fresh development stack**:

```powershell
docker compose exec -T -e RUN_COMPOSE_SMOKE=1 api pytest -q tests/test_compose_smoke.py
```

This checks the unmodified synthetic sample and creates/deletes only its own
uniquely named cascade-test trip. Do not run it against a deployed service.

## Evidence and remaining gates

- Native automated checks, browser workflow and generated video are locally verified.
- A fresh local checkout passed dependency setup, SQLite migrations/seed, API
  readiness, backend/frontend gates and Chrome smoke. A single-connection fixture
  rollback race was reproduced and fixed with async session serialization; a
  concurrent-create regression now runs before the walkthrough.
- The separate real-provider API workflow passed in 538.38 seconds using existing
  Qwen, Nominatim and routing providers: all five expected locations were within
  500 m, three routes and their transport worked, and bookings/expenses totaled
  EUR 690. It used synthetic inputs and a disposable database/cache.
- The recording was decoded by installed Chrome: 1440x1000, 9.8 seconds.
- Docker/Compose/PostgreSQL and hosted CI execution: not verified locally.
- Vision transport/validation/retries are tested with fakes; no live vision model
  was installed or downloaded.
- Human gold-label, itinerary and publication reviews remain human decisions.

## Implementation references

- [Ollama OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility)
- [Pillow image validation and decompression limits](https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.open)
- [Playwright configuration](https://playwright.dev/docs/test-configuration)
- [Playwright video lifecycle](https://playwright.dev/docs/videos)
- [Compose services](https://docs.docker.com/reference/compose-file/services/)
- [GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
