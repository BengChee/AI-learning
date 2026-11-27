# Intent: Trip Hub

- **Outcome:** A trip-planning hub where you paste messy itineraries from several sources and get one merged, deduplicated, geocoded list of places. It adds a map, a recommended way to reach each stop, bookings in one place, and a trip expense total.
- **User:** The author alone in v1. Data is modeled so multi-user can be added later.
- **Why now:** Portfolio project for AI engineer interviews. It should show depth beyond a thin LLM wrapper and build on an automation-engineering background.
- **Success:**
  - The LLM extraction, merge and geocoding pipeline is measured with an eval set, and the README reports the results.
  - `docker compose up` runs everything with seeded sample data.
  - The repo has an architecture diagram and a demo video.
- **Constraint:** Must involve real API calls (LLM, geocoding, routing) and be easy for an interviewer to run locally in Docker.
- **Out of scope (v1):** Email sync, live flight tracking, auth and multi-user, in-app booking.

## Notes

- AI centerpiece: messy itinerary extraction + merge + geocoding, with evals.
- Bookings enter by paste or upload and are parsed by the same LLM extractor.
- Transport comes from a routing API between consecutive stops.
- Expenses are manual entries plus costs pulled from bookings.
