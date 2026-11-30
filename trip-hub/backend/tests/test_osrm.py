import httpx
import pytest

from app.providers.ors import Profile, RouteResult, RoutingError
from app.providers.osrm import (
    EstimatingRouter,
    FallbackRouter,
    OSRMRouter,
    StraightLineRouter,
    haversine_m,
)

PARIS = (48.8566, 2.3522)
TOWER = (48.8584, 2.2945)


def osrm(handler: httpx.MockTransport) -> OSRMRouter:
    return OSRMRouter(client=httpx.AsyncClient(transport=handler))


async def test_osrm_parses_driving_route_and_sends_lng_lat() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        body = {"code": "Ok", "routes": [{"distance": 5179, "duration": 817.8}]}
        return httpx.Response(200, json=body)

    result = await osrm(httpx.MockTransport(handler)).route("driving-car", PARIS, TOWER)
    assert result == RouteResult(distance_m=5179, duration_s=817.8)
    assert "/driving/2.3522,48.8566;2.2945,48.8584" in str(seen[0].url)


async def test_osrm_no_route_returns_none_and_other_profiles_are_rejected() -> None:
    client = osrm(httpx.MockTransport(lambda r: httpx.Response(200, json={"code": "NoRoute"})))
    assert await client.route("driving-car", PARIS, TOWER) is None
    with pytest.raises(RoutingError):
        await client.route("foot-walking", PARIS, TOWER)


async def test_osrm_http_error_is_wrapped() -> None:
    client = osrm(httpx.MockTransport(lambda r: httpx.Response(500)))
    with pytest.raises(RoutingError):
        await client.route("driving-car", PARIS, TOWER)


@pytest.mark.parametrize("value", [-1, "NaN", "Infinity"])
@pytest.mark.parametrize("field", ["distance", "duration"])
async def test_osrm_rejects_invalid_costs_before_route_ranking(field: str, value: object) -> None:
    route = {"distance": 1000, "duration": 120, field: value}
    client = osrm(
        httpx.MockTransport(lambda r: httpx.Response(200, json={"code": "Ok", "routes": [route]}))
    )
    with pytest.raises(RoutingError):
        await client.route("driving-car", PARIS, TOWER)


class FixedDriving:
    async def route(
        self, profile: Profile, origin: tuple[float, float], dest: tuple[float, float]
    ) -> RouteResult | None:
        return RouteResult(distance_m=10_000, duration_s=900)


async def test_estimating_router_derives_walk_and_cycle_from_road_distance() -> None:
    router = EstimatingRouter(FixedDriving())
    drive = await router.route("driving-car", PARIS, TOWER)
    walk = await router.route("foot-walking", PARIS, TOWER)
    cycle = await router.route("cycling-regular", PARIS, TOWER)
    assert drive is not None and not drive.approximate
    assert walk is not None and walk.approximate and walk.duration_s == 7200  # 10 km at 5 km/h
    assert cycle is not None and cycle.duration_s == 2400  # 10 km at 15 km/h


async def test_straight_line_router_is_approximate_and_plausible() -> None:
    result = await StraightLineRouter().route("foot-walking", PARIS, TOWER)
    assert result is not None and result.approximate
    assert result.distance_m == pytest.approx(haversine_m(PARIS, TOWER) * 1.3, abs=1)
    assert 4_000 < haversine_m(PARIS, TOWER) < 5_000


async def test_fallback_router_uses_straight_line_only_on_failure() -> None:
    failing = osrm(httpx.MockTransport(lambda r: httpx.Response(500)))
    result = await FallbackRouter(failing, StraightLineRouter()).route("driving-car", PARIS, TOWER)
    assert result is not None and result.approximate

    working = await FallbackRouter(FixedDriving(), StraightLineRouter()).route(
        "driving-car", PARIS, TOWER
    )
    assert working == RouteResult(distance_m=10_000, duration_s=900)
