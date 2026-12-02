# Trip Hub

Turn several messy travel itineraries into a reviewed place list, map and travel
plan. Keep bookings, expenses and model-run history in the same workspace.
Built with FastAPI, React 19/TypeScript, PostgreSQL and optional local Ollama.

**[Watch the 10-second demo](docs/demo.webm)** (download/open the WebM if GitHub
does not play it inline). This is the real React/API/database flow with synthetic
model/geocoder/routing providers and live OpenStreetMap tiles, not a model-quality
benchmark. [Architecture](docs/architecture.md) · [Task status](tasks/todo.md) ·
[Engineering journal](docs/JOURNAL.md) · [Current handoff](docs/HANDOFF.md).

## Quickstart: Docker

Requires Docker Engine/Desktop with Compose v2.24+.

```powershell
Set-Location trip-hub
Copy-Item .env.example .env
docker compose up --build
```

Open **http://localhost:5173**; API docs: **http://localhost:8000/docs**.
The first startup creates a synthetic Paris weekend: five places, two fictional
bookings and EUR 690 of expenses. It needs no model, API key or account.
Deleting the sample does not make it return on restart. Existing trips are not
modified or supplemented by initialization.

For itinerary and text-booking extraction, choose one:

- Already running host Ollama: set
  `COMPOSE_LLM_BASE_URL=http://host.docker.internal:11434/v1` in `.env`.
- Container Ollama: `docker compose --profile llm up --build`. This **downloads**
  `qwen2.5:7b-instruct`; wait for `ollama-pull` to finish before importing.
- Another OpenAI-compatible provider: set `COMPOSE_LLM_BASE_URL`, `LLM_MODEL`
  and `LLM_API_KEY`. Hosted providers may charge and receive your input.

Services bind only to loopback. `docker compose down` stops them and retains
database/model volumes. Do not use `down --volumes` on data you want to keep.
Docker execution has not been verified on the development machine because Docker
is unavailable; CI includes a fresh Compose/PostgreSQL check.

## Native Windows setup

Requires Python 3.12+ and Node 26. Run the backend in one PowerShell terminal:

```powershell
Set-Location trip-hub\backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
$env:DATABASE_URL = "sqlite:///./dev.db"
$env:LLM_BASE_URL = "http://localhost:11434/v1"
$env:LLM_TIMEOUT_SECONDS = "600"
$env:LLM_INPUT_USD_PER_MILLION = "0"
$env:LLM_OUTPUT_USD_PER_MILLION = "0"
.\.venv\Scripts\alembic upgrade head
.\.venv\Scripts\python -m app.seed
.\.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

In another terminal:

```powershell
Set-Location trip-hub\frontend
npm ci --ignore-scripts
npm run dev
```

Run an **already installed** Ollama separately with `ollama serve`; import needs
the configured model to be installed. Native backend settings read environment
variables or `backend\.env`, not the parent `trip-hub\.env`. Restart the API after
backend/configuration changes. SQLite is the local convenience path; Compose
uses PostgreSQL.

For an existing native database, stop the API and make a consistent SQLite backup
before running `alembic upgrade head`, then restart the API. Migration `0009`
preserves existing rows, prevents trip-ID reuse and reserves IDs still referenced
by legacy orphan records. Application connections now enforce foreign keys, so
future trip deletions cascade to places, runs, bookings and expenses. Historical
orphans are retained unchanged pending an explicit recovery decision; upgrading
does not repair or delete them. Downgrading below `0009` removes the ID-reuse
protection.

The default model-request timeout is 120 seconds. The native example explicitly
allows 600 seconds for slow local inference; this is a per-request network timeout,
not an end-to-end import deadline.

## Try the workflow

1. Open the sample to inspect its map, transport and EUR 690 budget.
2. Create a new Paris trip and paste three overlapping itineraries. The pipeline
   extracts, geocodes and deduplicates. Re-importing a place that is clearly
   already saved (same name nearby, or same name when unlocated) joins the saved
   place: its ID, name, location, status and your resolution are kept, the new
   source is appended to its provenance, and the review screen marks it
   **Already in trip**. Borderline matches (e.g. a different name at the same
   spot) are put to the model: "same" joins, "different" or a failed call adds a
   new place. A re-import on a different day flags the saved place's day for
   review without changing it. Run history shows how many places each import
   added and how many were already in the trip (runs imported before migration
   0011 say "not recorded").
3. Review ambiguous locations and day conflicts. Never trust a pin just because
   the model or geocoder assigned high confidence.
4. Select 2–8 mapped places and a starting point in **Best routes**. Five places
   yield 24 fixed-start orders, ranked by estimated driving time.
5. **Show transport for Route N** refreshes Getting around. **Use itinerary order**
   restores the original view; neither action saves a reorder.
6. Paste fictional flight/hotel confirmations, correct extracted details and add
   a manual expense. Booking changes refresh totals without losing form drafts.
7. Inspect **Import run history** for model, tokens, LLM latency, failures and
   estimated API cost.

### Images and privacy

Bookings accept text, text-bearing PDF, PNG, JPEG and WebP (5 MB maximum).
Images additionally require `LLM_VISION_MODEL` to name an already installed
vision-capable model on the same provider. The default text model cannot read
images. No image model is downloaded automatically.

Image bytes are validated, limited to a single frame/20 megapixels, re-encoded
without EXIF/GPS metadata and excluded from disk caching. Missing configuration
produces an actionable error. Scanned PDFs have no extractable text; convert a
page to an image or paste its text. Live vision quality has not been verified.

Use synthetic confirmations for demos. There is **no authentication**: default-user
scoping is not access control for a public deployment. Text-model responses can
remain in `backend\.cache\llm`; deleting a trip does not erase that cache. Local
databases, caches and `.env` files are ignored and excluded from container images.

## Evaluation and cost

| Evaluation | Extraction F1 | Geocode within 500 m | Merge F1 | Schema validity |
|---|---:|---:|---:|---:|
| Historical live Qwen baseline | 0.972 | 0.868 | 0.915 | 1.000 |
| Offline recorded replay with context guards | 0.972 | 0.868 | 0.915 | 1.000 |
| Required minimum | 0.850 | 0.850 | 0.850 | 0.980 |

15 itineraries / 30 sources; [historical report](backend/evals/results/qwen2.5_7b-instruct.md)
and [current recorded report](backend/evals/results/recorded-qwen2.5_7b-instruct.md).
The historical run used 30,515 tokens and 1,801.6 seconds of summed uncached LLM
latency, **not** elapsed time or a cold benchmark. Offline replay makes no network
calls; zero replay latency is not a speed improvement.

The known Nishiki Market/Maryland and West Lake/Hangzhou errors now require
review instead of silently choosing a distant candidate. Recorded evaluation
preserved aggregate accuracy after accommodating same-country intercity stops.
Other errors, missing gold labels and author-estimated coordinates still need
human review. Do not interpret aggregate scores as production certification.

**Local Ollama API cost per import: USD 0** (no per-token API charge); electricity
and hardware costs are not measured. Run-history estimates require explicitly
configured `LLM_INPUT_USD_PER_MILLION` and `LLM_OUTPUT_USD_PER_MILLION`, both zero
for local Ollama. Missing rates or failed-source usage remain **Not recorded**,
not zero. Historical estimates are persisted rather than recalculated at today's
prices. Cached replies count toward displayed tokens; mixed cached retries can
overestimate API charges.

**Run traces:** with `STORE_RUN_TRACES=true` (default), each import stores the full
extract prompts, every raw reply and validation error, and the parsed output per
source, then each place's geocoder query, outcome and candidates, then every
borderline merge question with its prompt, reply and verdict, in pipeline order;
open them from run history with **Show trace**. Traces contain pasted
itinerary text and are deleted with their run or trip; **Delete trace** (after a
confirmation) removes one run's trace and keeps its metadata. There is no automatic
size or age limit. Runs imported while capture
was off, or before migration 0010, say so instead of showing an empty trace. The
on-disk LLM reply cache (`LLM_CACHE_DIR`) is separate and is not cleared.

## Checks

From `trip-hub\backend`:

```powershell
.\.venv\Scripts\pytest -q
.\.venv\Scripts\ruff check .
.\.venv\Scripts\ruff format --check .
.\.venv\Scripts\mypy .
.\.venv\Scripts\python -m evals.run --recorded --check
```

The recorded gate requires the full dataset, all original targets and **no drop**
from `evals\results\recorded-baseline.json`. Missing recordings fail closed rather
than calling a service. `python -m evals.run` is the separate gold-answer oracle
plumbing check, **not a model baseline**. `--live` calls real providers.

From `trip-hub\frontend`:

```powershell
npm test
npm run lint
npm run build
npm audit --audit-level=high
$env:TRIPHUB_PYTHON = (Resolve-Path ..\backend\.venv\Scripts\python.exe).Path
npm run test:e2e
```

Browser smoke needs installed Google Chrome, uses a disposable browser profile
and an in-memory API on ports 5181/8011, and never modifies `dev.db`. It exercises
seed data, three-source import, five-place ranking, selection, booking edits,
expenses, history and 320/768/1024/1440 layouts. Model/geocoder/router and default
map tiles are deterministic fixtures. No browser/model download is automatic.
See [demo reproduction](docs/architecture.md#demo-and-live-checks).

[GitHub Actions](../.github/workflows/trip-hub-ci.yml) checks Python lint/format/
types/tests, recorded eval, frontend lint/tests/build/audit/browser flow, a fresh
Compose seed/cascade smoke, and Gitleaks. Actions are commit-pinned and use a
read-only token. Hosted execution and branch-protection requirements must be
confirmed after publication; local checks do not prove CI green.

## Deliberate limits

- Eight-stop route cap: at most 5,040 permutations, 49 directed lookups, 60 seconds.
  No live traffic, opening hours, parking, visit duration or mixed-mode optimization.
- Keyless OSRM driving by default; optional ORS. Walk/cycle without ORS, transit,
  costs and straight-line fallbacks are estimates, visibly labeled.
- Static illustrative FX, not live exchange rates or accounting-grade money.
- Single-user/local showcase, not a hardened public service.
- Docker/PostgreSQL execution, live vision and human release sign-off remain open.

Map/geocoding data: [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)
(ODbL); routing estimates may use [OSRM](https://project-osrm.org/).
