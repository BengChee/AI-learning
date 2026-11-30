from collections.abc import Mapping

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_router
from app.main import app
from app.models.place import Place
from app.models.trip import Trip
from app.pipeline.transport import Leg, build_leg
from app.providers.ors import ORSRouter, Profile, RouteResult, RoutingError


class FakeRouter:
    """Returns canned (distance_m, duration_s) per profile; None means no route."""

    def __init__(self, table: Mapping[str, tuple[float, float] | None]) -> None:
        self.table = table
        self.calls = 0

    async def route(
        self, profile: Profile, origin: tuple[float, float], dest: tuple[float, float]
    ) -> RouteResult | None:
        self.calls += 1
        row = self.table.get(profile)
        return RouteResult(distance_m=row[0], duration_s=row[1]) if row else None


NEAR = {"driving-car": (900, 180), "foot-walking": (1000, 720), "cycling-regular": (950, 300)}
MID = {"driving-car": (6000, 600), "foot-walking": (6500, 4700), "cycling-regular": (6200, 1500)}
FAR = {
    "driving-car": (80_000, 3600),
    "foot-walking": (82_000, 60_000),
    "cycling-regular": (81_000, 18_000),
}


async def leg(table: Mapping[str, tuple[float, float] | None]) -> Leg:
    return await build_leg(FakeRouter(table), 1, 2, (0.0, 0.0), (0.0, 0.1))


async def test_short_hop_recommends_walking() -> None:
    result = await leg(NEAR)
    assert result.recommended == "walk"
    assert {o.mode for o in result.options} == {"walk", "cycle", "drive", "transit"}


async def test_medium_hop_recommends_cycling() -> None:
    assert (await leg(MID)).recommended == "cycle"


async def test_far_hop_drives_and_costs_fuel() -> None:
    result = await leg(FAR)
    assert result.recommended == "drive"
    drive = next(o for o in result.options if o.mode == "drive")
    assert drive.cost_usd == 12.0  # 80 km * 0.15


async def test_transit_is_marked_approximate() -> None:
    result = await leg(FAR)
    transit = next(o for o in result.options if o.mode == "transit")
    assert transit.approximate
    assert not any(o.approximate for o in result.options if o.mode != "transit")


async def test_no_route_gives_no_recommendation() -> None:
    result = await leg({})
    assert result.options == []
    assert result.recommended is None


async def test_ors_client_parses_response_and_sends_lng_lat() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200, json={"routes": [{"summary": {"distance": 1234.5, "duration": 99.0}}]}
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    result = await ORSRouter("k", client=client).route("foot-walking", (48.8, 2.3), (48.9, 2.4))
    assert result == RouteResult(distance_m=1234.5, duration_s=99.0)
    assert seen[0].headers["Authorization"] == "k"
    assert b"[[2.3,48.8],[2.4,48.9]]" in seen[0].content.replace(b" ", b"")


async def test_ors_client_errors_are_wrapped() -> None:
    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    with pytest.raises(RoutingError):
        await ORSRouter("k", client=client).route("driving-car", (0, 0), (1, 1))


def test_legs_endpoint_orders_by_day_caches_and_skips_unlocated(client: TestClient) -> None:
    trip_id = client.post("/trips", json={"name": "T", "home_currency": "USD"}).json()["id"]
    session = next(app.dependency_overrides[get_db]())
    session.add_all(
        [
            Place(trip_id=trip_id, name="B", lat=0.0, lng=0.01, status="ok", day=2),
            Place(trip_id=trip_id, name="A", lat=0.0, lng=0.0, status="ok", day=1),
            Place(trip_id=trip_id, name="Lost", lat=None, lng=None, status="not_found", day=1),
        ]
    )
    session.commit()
    fake = FakeRouter(NEAR)
    app.dependency_overrides[get_router] = lambda: fake

    response = client.get(f"/trips/{trip_id}/legs")
    assert response.status_code == 200
    legs = response.json()
    assert len(legs) == 1
    assert legs[0]["recommended"] == "walk"
    assert fake.calls == 3


def test_legs_endpoint_reports_routing_failure_as_502(client: TestClient) -> None:
    class FailingRouter:
        async def route(
            self, profile: Profile, origin: tuple[float, float], dest: tuple[float, float]
        ) -> RouteResult | None:
            raise RoutingError("boom")

    app.dependency_overrides[get_router] = lambda: FailingRouter()
    trip_id = client.post("/trips", json={"name": "T", "home_currency": "USD"}).json()["id"]
    session = next(app.dependency_overrides[get_db]())
    session.add_all(
        [
            Place(trip_id=trip_id, name="A", lat=0.0, lng=0.0, status="ok", day=1),
            Place(trip_id=trip_id, name="B", lat=0.0, lng=0.01, status="ok", day=1),
        ]
    )
    session.commit()
    assert client.get(f"/trips/{trip_id}/legs").status_code == 502


def test_legs_unknown_trip_is_404(client: TestClient) -> None:
    app.dependency_overrides[get_router] = lambda: FakeRouter(NEAR)
    assert client.get("/trips/999/legs").status_code == 404


async def test_cached_router_hits_db_on_repeat(client: TestClient) -> None:
    from app.providers.route_cache import CachedRouter

    session = next(app.dependency_overrides[get_db]())
    fake = FakeRouter({"foot-walking": (10, 5)})
    cached = CachedRouter(fake, session)
    first = await cached.route("foot-walking", (1.0, 2.0), (1.0, 2.1))
    second = await cached.route("foot-walking", (1.0, 2.0), (1.0, 2.1))
    assert first == second
    assert await cached.route("driving-car", (1.0, 2.0), (1.0, 2.1)) is None
    assert await cached.route("driving-car", (1.0, 2.0), (1.0, 2.1)) is None
    assert (fake.calls, cached.hits, cached.misses) == (2, 2, 2)


async def test_cached_router_handles_another_request_filling_the_same_edge(
    client: TestClient,
) -> None:
    from app.providers.route_cache import CachedRouter

    session = next(app.dependency_overrides[get_db]())

    class RacingRouter:
        async def route(
            self, profile: Profile, origin: tuple[float, float], dest: tuple[float, float]
        ) -> RouteResult | None:
            # The itinerary legs request can finish this edge while route ranking awaits it.
            with Session(session.get_bind()) as other:
                await CachedRouter(FakeRouter({"driving-car": (1000, 100)}), other).route(
                    profile, origin, dest
                )
            return RouteResult(distance_m=1100, duration_s=110)

    cached = CachedRouter(RacingRouter(), session)
    first = await cached.route("driving-car", (1.0, 2.0), (1.0, 2.1))
    repeated = await cached.route("driving-car", (1.0, 2.0), (1.0, 2.1))
    assert first == repeated == RouteResult(distance_m=1000, duration_s=100)


def test_legs_follow_selected_route_order_without_changing_places(client: TestClient) -> None:
    trip_id = client.post("/trips", json={"name": "Route selection"}).json()["id"]
    session = next(app.dependency_overrides[get_db]())
    places = [
        Place(trip_id=trip_id, name=name, lat=0, lng=index / 100, status="ok", day=index + 1)
        for index, name in enumerate(["A", "B", "C", "D"])
    ]
    session.add_all(places)
    session.commit()
    before = client.get(f"/trips/{trip_id}/places").json()
    fake = FakeRouter(NEAR)
    app.dependency_overrides[get_router] = lambda: fake
    order = [places[2].id, places[0].id, places[3].id]

    response = client.get(f"/trips/{trip_id}/legs", params={"place_ids": order})
    assert response.status_code == 200
    assert [(leg["from_place_id"], leg["to_place_id"]) for leg in response.json()] == [
        (order[0], order[1]),
        (order[1], order[2]),
    ]
    assert all(leg["recommended"] == "walk" for leg in response.json())
    assert fake.calls == 6
    assert client.get(f"/trips/{trip_id}/places").json() == before

    original = client.get(f"/trips/{trip_id}/legs").json()
    assert [(leg["from_place_id"], leg["to_place_id"]) for leg in original] == [
        (places[0].id, places[1].id),
        (places[1].id, places[2].id),
        (places[2].id, places[3].id),
    ]


@pytest.mark.parametrize(
    ("selection", "status"),
    [
        ([1], 422),
        ([1, 1], 422),
        (list(range(1, 10)), 422),
        ([0, 1], 422),
        ([1, 999], 404),
        ([1, 2], 404),
        ([1, 3], 404),
        ([1, 4], 422),
    ],
)
def test_selected_legs_reject_invalid_or_inaccessible_places(
    client: TestClient, selection: list[int], status: int
) -> None:
    trip_id = client.post("/trips", json={"name": "Route selection"}).json()["id"]
    session = next(app.dependency_overrides[get_db]())
    session.add(Trip(id=999, name="Another trip"))
    session.flush()
    session.add_all(
        [
            Place(id=1, trip_id=trip_id, name="A", lat=0, lng=0, status="ok"),
            Place(id=2, trip_id=trip_id, user_id="other", name="B", lat=0, lng=1, status="ok"),
            Place(id=3, trip_id=999, name="C", lat=0, lng=2, status="ok"),
            Place(id=4, trip_id=trip_id, name="Lost", lat=None, lng=None, status="not_found"),
        ]
    )
    session.commit()
    fake = FakeRouter(NEAR)
    app.dependency_overrides[get_router] = lambda: fake
    response = client.get(f"/trips/{trip_id}/legs", params={"place_ids": selection})
    assert response.status_code == status
    assert fake.calls == 0
