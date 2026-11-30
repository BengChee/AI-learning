import asyncio
from collections.abc import Iterator
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.db import get_db
from app.deps import get_router
from app.main import app
from app.models.place import Place
from app.models.trip import Trip
from app.pipeline.route_recommendations import recommend_routes
from app.providers.ors import Profile, RouteResult, RoutingError


class DirectedRouter:
    def __init__(self) -> None:
        self.edges: dict[tuple[int, int], RouteResult | None] = {}
        self.calls: list[tuple[int, int]] = []

    async def route(
        self, profile: Profile, origin: tuple[float, float], dest: tuple[float, float]
    ) -> RouteResult | None:
        assert profile == "driving-car"
        pair = int(origin[0]), int(dest[0])
        self.calls.append(pair)
        return self.edges.get(pair, RouteResult(distance_m=1000, duration_s=100))


def stops(count: int) -> dict[int, tuple[float, float]]:
    return {i: (float(i), 0.0) for i in range(1, count + 1)}


async def test_five_places_compare_all_orders_and_rank_directed_totals() -> None:
    routing = DirectedRouter()
    for pair, seconds in {
        (1, 2): 1,
        (2, 3): 1,
        (3, 4): 1,
        (4, 5): 1,
        (3, 5): 2,
        (5, 4): 2,
        (2, 4): 2,
        (4, 3): 2,
    }.items():
        routing.edges[pair] = RouteResult(duration_s=seconds, distance_m=seconds * 10)
    result = await recommend_routes(routing, stops(5), 1)
    assert result.orders_evaluated == result.feasible_orders == 24
    assert [r.place_ids for r in result.routes] == [
        [1, 2, 3, 4, 5],
        [1, 2, 3, 5, 4],
        [1, 2, 4, 3, 5],
    ]
    assert [r.duration_s for r in result.routes] == [4, 6, 7]
    assert [r.distance_m for r in result.routes] == [40, 60, 70]
    assert len(routing.calls) == len(set(routing.calls)) == 16
    assert not result.approximate


async def test_ties_use_distance_then_ids_independent_of_selection_order() -> None:
    routing = DirectedRouter()
    routing.edges[1, 3] = RouteResult(duration_s=100, distance_m=900)
    result = await recommend_routes(routing, {3: (3, 0), 2: (2, 0), 1: (1, 0)}, 1)
    assert [r.place_ids for r in result.routes] == [[1, 3, 2], [1, 2, 3]]
    routing.edges.clear()
    result = await recommend_routes(routing, {3: (3, 0), 2: (2, 0), 1: (1, 0)}, 1)
    assert [r.place_ids for r in result.routes] == [[1, 2, 3], [1, 3, 2]]


async def test_unreachable_edges_skip_orders_and_can_leave_no_results() -> None:
    routing = DirectedRouter()
    routing.edges[1, 2] = None
    result = await recommend_routes(routing, stops(3), 1)
    assert result.orders_evaluated == 2
    assert result.feasible_orders == 1
    assert [r.place_ids for r in result.routes] == [[1, 3, 2]]
    routing.edges[1, 3] = None
    result = await recommend_routes(routing, stops(3), 1)
    assert result.feasible_orders == 0
    assert result.routes == []


async def test_fallback_flags_the_comparison_even_if_winner_uses_only_road_routes() -> None:
    routing = DirectedRouter()
    routing.edges[1, 3] = RouteResult(duration_s=500, distance_m=5000, approximate=True)
    result = await recommend_routes(routing, stops(3), 1)
    assert result.approximate
    assert not result.routes[0].approximate
    assert result.routes[1].approximate


@pytest.mark.parametrize(("count", "start", "orders", "pairs"), [(2, 2, 1, 1), (8, 4, 5040, 49)])
async def test_limits_keep_work_bounded(count: int, start: int, orders: int, pairs: int) -> None:
    routing = DirectedRouter()
    result = await recommend_routes(routing, stops(count), start)
    assert result.orders_evaluated == result.feasible_orders == orders
    assert len(result.routes) == min(3, orders)
    assert all(r.place_ids[0] == start and len(set(r.place_ids)) == count for r in result.routes)
    assert len(routing.calls) == len(set(routing.calls)) == pairs


@pytest.fixture
def route_trip(client: TestClient) -> Iterator[tuple[int, list[int], DirectedRouter]]:
    trip_id = client.post("/trips", json={"name": "Route test"}).json()["id"]
    with next(app.dependency_overrides[get_db]()) as db:
        places = [
            Place(trip_id=trip_id, name=f"Stop {i}", lat=float(i), lng=0, status="ok", day=i)
            for i in range(1, 6)
        ]
        db.add_all(places)
        db.commit()
        ids = [p.id for p in places]
    routing = DirectedRouter()
    app.dependency_overrides[get_router] = lambda: routing
    yield trip_id, ids, routing


def test_api_returns_recommendations_without_changing_itinerary(
    client: TestClient, route_trip: tuple[int, list[int], DirectedRouter]
) -> None:
    trip_id, ids, _ = route_trip
    before = client.get(f"/trips/{trip_id}/places").json()
    response = client.post(
        f"/trips/{trip_id}/route-recommendations",
        json={"place_ids": ids, "start_place_id": ids[2]},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["orders_evaluated"] == 24
    assert len(body["routes"]) == 3
    assert all(r["place_ids"][0] == ids[2] for r in body["routes"])
    assert client.get(f"/trips/{trip_id}/places").json() == before


@pytest.mark.parametrize(
    "payload",
    [
        {"place_ids": [], "start_place_id": 1},
        {"place_ids": [1], "start_place_id": 1},
        {"place_ids": list(range(1, 10)), "start_place_id": 1},
        {"place_ids": [1, 1], "start_place_id": 1},
        {"place_ids": [1, 2], "start_place_id": 3},
        {"place_ids": [True, 2], "start_place_id": True},
        {"place_ids": ["1", 2], "start_place_id": 2},
        {"place_ids": [0, 2], "start_place_id": 2},
    ],
)
def test_invalid_requests_never_call_provider(
    client: TestClient,
    route_trip: tuple[int, list[int], DirectedRouter],
    payload: dict[str, object],
) -> None:
    trip_id, _, routing = route_trip
    response = client.post(f"/trips/{trip_id}/route-recommendations", json=payload)
    assert response.status_code == 422
    assert routing.calls == []


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ("missing_trip", 404),
        ("foreign_trip", 404),
        ("foreign_place", 404),
        ("other_trip_place", 404),
        ("missing_place", 404),
        ("unlocated", 422),
        ("bad_latitude", 422),
        ("bad_longitude", 422),
        ("infinite", 422),
    ],
)
def test_place_and_trip_boundaries_before_provider_calls(
    client: TestClient, route_trip: tuple[int, list[int], DirectedRouter], change: str, code: int
) -> None:
    trip_id, ids, routing = route_trip
    with next(app.dependency_overrides[get_db]()) as db:
        place = db.get(Place, ids[1])
        trip = db.get(Trip, trip_id)
        assert place is not None and trip is not None
        if change == "missing_trip":
            trip_id = 9999
        elif change == "foreign_trip":
            trip.user_id = "another-user"
        elif change == "foreign_place":
            place.user_id = "another-user"
        elif change == "other_trip_place":
            other_trip = Trip(name="Another trip")
            db.add(other_trip)
            db.flush()
            place.trip_id = other_trip.id
        elif change == "missing_place":
            ids[1] = 9999
        elif change == "unlocated":
            place.lat = None
        elif change == "bad_latitude":
            place.lat = 91
        elif change == "bad_longitude":
            place.lng = -181
        elif change == "infinite":
            place.lat = float("inf")
        db.commit()
    response = client.post(
        f"/trips/{trip_id}/route-recommendations",
        json={"place_ids": ids[:2], "start_place_id": ids[0]},
    )
    assert response.status_code == code
    assert routing.calls == []


@pytest.mark.parametrize(
    ("error", "code"), [(RoutingError("private provider details"), 502), (TimeoutError(), 504)]
)
def test_provider_failure_is_reported_without_internal_details(
    client: TestClient,
    route_trip: tuple[int, list[int], DirectedRouter],
    error: Exception,
    code: int,
) -> None:
    trip_id, ids, _ = route_trip
    with patch("app.api.transport.recommend_routes", side_effect=error):
        response = client.post(
            f"/trips/{trip_id}/route-recommendations",
            json={"place_ids": ids, "start_place_id": ids[0]},
        )
    assert response.status_code == code
    assert "private provider details" not in response.text


@pytest.mark.parametrize("endpoint", ["route-recommendations", "legs"])
def test_slow_provider_is_cancelled_at_calculation_deadline(
    client: TestClient, route_trip: tuple[int, list[int], DirectedRouter], endpoint: str
) -> None:
    trip_id, ids, _ = route_trip
    cancelled = []

    class SlowRouter:
        async def route(
            self, profile: Profile, origin: tuple[float, float], dest: tuple[float, float]
        ) -> RouteResult | None:
            try:
                await asyncio.sleep(10)
            finally:
                cancelled.append(True)
            return None

    app.dependency_overrides[get_router] = SlowRouter
    with patch("app.api.transport.ROUTE_TIMEOUT_SECONDS", 0.01):
        response = (
            client.get(f"/trips/{trip_id}/legs", params={"place_ids": ids})
            if endpoint == "legs"
            else client.post(
                f"/trips/{trip_id}/route-recommendations",
                json={"place_ids": ids, "start_place_id": ids[0]},
            )
        )
    assert response.status_code == 504
    assert cancelled == [True]
