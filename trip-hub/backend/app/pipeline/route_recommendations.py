import itertools
import math

from app.providers.ors import Router, RouteResult
from app.schemas.route_recommendations import RouteRecommendation, RouteRecommendations


async def recommend_routes(
    routing: Router, stops: dict[int, tuple[float, float]], start_place_id: int
) -> RouteRecommendations:
    """Rank all orders for a validated selection of 2–8 places, with a fixed start."""
    remaining = sorted(place_id for place_id in stops if place_id != start_place_id)
    matrix: dict[tuple[int, int], RouteResult | None] = {}
    # No order returns to the start. Fetch directed edges once, serially: the cached
    # router shares a SQLAlchemy session and must not be used by concurrent tasks.
    for origin in sorted(stops):
        for dest in remaining:
            if origin != dest:
                matrix[origin, dest] = await routing.route(
                    "driving-car", stops[origin], stops[dest]
                )

    candidates: list[RouteRecommendation] = []
    for tail in itertools.permutations(remaining):
        order = [start_place_id, *tail]
        legs: list[RouteResult] = []
        for pair in itertools.pairwise(order):
            leg = matrix[pair]
            if leg is None:
                break
            legs.append(leg)
        else:
            candidates.append(
                RouteRecommendation(
                    place_ids=order,
                    duration_s=math.fsum(leg.duration_s for leg in legs),
                    distance_m=math.fsum(leg.distance_m for leg in legs),
                    approximate=any(leg.approximate for leg in legs),
                )
            )
    candidates.sort(key=lambda route: (route.duration_s, route.distance_m, route.place_ids))
    return RouteRecommendations(
        orders_evaluated=math.factorial(len(remaining)),
        feasible_orders=len(candidates),
        approximate=any(leg.approximate for leg in matrix.values() if leg is not None),
        routes=candidates[:3],
    )
