# Spec Delta: Top-three driving routes — V1.1

Status: implemented (scope confirmed in conversation on 2026-11-30; route-selection follow-up requested later that day).
Inherits project conventions and boundaries from `SPEC.md`.

## Objective

Help a traveler choose an efficient order for visiting selected places. Compare every
order instead of relying on the imported itinerary order or an LLM's guess.

## Current behavior

The Transport feature lists mode recommendations between consecutive itinerary stops.
It does not compare alternative visit orders.

## New behavior

- Select 2–8 distinct mapped places from the current trip and explicitly choose one as
  the start. Visit every selected place exactly once and finish anywhere.
- Compare all `(n - 1)!` orders using total estimated driving time. Five places mean
  24 orders; eight mean 5,040. Break ties by distance, then ordered place IDs.
- Show up to three distinct feasible routes with ordered place names, total estimated
  driving time and distance, and the number of orders compared.
- Keep imported day assignments, place records and transport recommendation rules
  unchanged. These recommendations ignore days, opening hours and time at attractions.
- Use the existing cached routing provider. Fetch each required directed pair only once
  per calculation (at most 49 pairs), not once per candidate order. Direction matters.
- Exclude orders containing an unreachable leg. Show an explicit empty result when no
  order works; show fewer than three when fewer are possible.
- Preserve approximate-route flags. If any comparison used a straight-line fallback,
  flag the overall ranking, not just routes containing that fallback.
- Bound provider work to 60 seconds; surface provider failure or timeout explicitly.

## API contract

`POST /trips/{trip_id}/route-recommendations`

Request: `{"place_ids": [1, 2, 3], "start_place_id": 1}`.

Response:

```json
{
  "orders_evaluated": 2,
  "feasible_orders": 2,
  "approximate": false,
  "routes": [
    {
      "place_ids": [1, 3, 2],
      "duration_s": 600,
      "distance_m": 4000,
      "approximate": false
    }
  ]
}
```

The illustrative response above shows one route's shape; return up to three feasible
orders. IDs must be positive integers, unique, and owned by the default user within
this trip. Start must be selected. Reject unlocated or invalid coordinates with 422,
missing/foreign resources with 404, provider failure with 502 and timeout with 504.
The endpoint only writes the existing route cache, never itinerary records.

## Selected-route transport follow-up (2026-11-30)

- Each route card has a **Show transport for Route N** button and a visible selected state.
  Selection refreshes **Getting around** to show only that route's consecutive stops,
  in its exact order, with the existing per-leg mode recommendations.
- Add the optional repeated `place_ids` query parameter to `GET /trips/{trip_id}/legs`.
  Example: `?place_ids=1&place_ids=3&place_ids=2` returns legs 1 -> 3 and 3 -> 2.
  Validate 2–8 distinct positive IDs, ownership and valid coordinates before routing.
  Missing/foreign places return 404, invalid selection returns 422, provider failures
  return 502 and the selected-route 60-second deadline returns 504.
- Without this parameter, preserve the existing saved-itinerary order and behavior.
- Cancel abandoned client requests, hide previous legs while loading, ignore late
  responses and show an explicit error/retry control on failure.
- **Use itinerary order**, changed planner inputs, a new calculation or changed places
  reset the active selection. Selection is temporary UI state, not a saved reorder.
- Route ranking stays driving-only; Getting around can recommend walking, cycling,
  driving or estimated transit for each leg, using the existing rules and labels.

## Implementation and verification

1. Add request/result schemas and exhaustive ranking in the transport pipeline; expose
   the endpoint in the existing transport router. Test directed costs, ties, limits,
   unreachable legs, fallback flags and ownership before integrating the UI.
2. Add a React route planner with selection/start controls, loading, errors, empty
   results and ranked cards. Clear stale results when inputs change and cancel abandoned
   requests. Reuse shared panels, form controls and responsive styles.
3. Verify with deterministic pytest and Vitest cases, build/lint/type checks and an
   isolated browser with synthetic data. Never modify the user's local database.

Commands from `backend`: `.\.venv\Scripts\python -m pytest -q`,
`.\.venv\Scripts\python -m ruff check .`,
`.\.venv\Scripts\python -m ruff format --check .`,
`.\.venv\Scripts\python -m mypy .`.
Commands from `frontend`: `npm test`, `npm run lint`, `npm run build`.

## Success criteria

- A five-place directed fixture evaluates 24 orders and returns the correct top three
  sums, with the selected place first in each.
- Invalid or foreign input triggers no provider calls; eight-place inputs remain
  bounded at 5,040 orders and 49 pair lookups.
- The UI displays names, units and limitations, never presents estimates as live
  traffic or guaranteed drivable routes, and does not silently reorder the itinerary.
- Switching route cards updates transport in the selected order, including rapid
  switches with out-of-order responses; resets restore the original itinerary order.

## Boundaries and deferred work

No new dependencies, database schema, paid services, auth changes or LLM calls.
No live traffic, road-alternative routing between the same two stops, walking/cycling
optimization, round trips, fixed finish, opening-hour constraints, saving an order to
the itinerary, or route-line drawing. More than eight places needs a separately agreed
optimization strategy.

## Open questions

None blocking the confirmed first version.
