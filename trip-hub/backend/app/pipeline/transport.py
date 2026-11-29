"""Transport options between consecutive stops: routed legs plus a rule-based recommendation."""

from pydantic import BaseModel

from app.providers.ors import PROFILES, Profile, Router

MODE_BY_PROFILE: dict[Profile, str] = {
    "driving-car": "drive",
    "foot-walking": "walk",
    "cycling-regular": "cycle",
}
# Rough planning constants, not quotes. Costs are in USD.
DRIVE_COST_PER_KM = 0.15
TRANSIT_BASE_COST = 1.5
TRANSIT_COST_PER_KM = 0.10
TRANSIT_SLOWDOWN = 1.6
TRANSIT_WAIT_S = 600
WALK_MAX_S = 20 * 60
CYCLE_MAX_S = 30 * 60
CYCLE_MAX_M = 8_000


class TransportOption(BaseModel):
    mode: str
    distance_m: float
    duration_s: float
    cost_usd: float
    approximate: bool = False


class Leg(BaseModel):
    from_place_id: int
    to_place_id: int
    options: list[TransportOption]
    recommended: str | None
    rationale: str


def recommend(options: list[TransportOption]) -> tuple[str | None, str]:
    by_mode = {o.mode: o for o in options}
    walk, cycle = by_mode.get("walk"), by_mode.get("cycle")
    drive, transit = by_mode.get("drive"), by_mode.get("transit")
    if walk and walk.duration_s <= WALK_MAX_S:
        return "walk", f"Short walk (about {round(walk.duration_s / 60)} min), free."
    if cycle and cycle.duration_s <= CYCLE_MAX_S and cycle.distance_m <= CYCLE_MAX_M:
        return "cycle", f"Cycling takes about {round(cycle.duration_s / 60)} min and is free."
    if transit and drive and transit.duration_s <= drive.duration_s * 1.3 + TRANSIT_WAIT_S:
        return "transit", "Transit is cheaper than driving with a similar travel time (estimate)."
    if drive:
        return (
            "drive",
            f"Too far to walk or cycle comfortably; about {round(drive.duration_s / 60)} min by car.",
        )
    return None, "No route found between these stops."


def _estimate_transit(drive: TransportOption) -> TransportOption:
    km = drive.distance_m / 1000
    return TransportOption(
        mode="transit",
        distance_m=drive.distance_m,
        duration_s=drive.duration_s * TRANSIT_SLOWDOWN + TRANSIT_WAIT_S,
        cost_usd=round(TRANSIT_BASE_COST + TRANSIT_COST_PER_KM * km, 2),
        approximate=True,
    )


async def build_leg(
    router: Router,
    from_id: int,
    to_id: int,
    origin: tuple[float, float],
    dest: tuple[float, float],
) -> Leg:
    options: list[TransportOption] = []
    for profile in PROFILES:
        result = await router.route(profile, origin, dest)
        if result is None:
            continue
        mode = MODE_BY_PROFILE[profile]
        cost = round(result.distance_m / 1000 * DRIVE_COST_PER_KM, 2) if mode == "drive" else 0.0
        options.append(
            TransportOption(
                mode=mode,
                distance_m=round(result.distance_m),
                duration_s=round(result.duration_s),
                cost_usd=cost,
                approximate=result.approximate,
            )
        )
    drive = next((o for o in options if o.mode == "drive"), None)
    if drive:
        # ORS has no transit profile in the free tier, so transit is derived from the drive leg.
        options.append(_estimate_transit(drive))
    recommended, rationale = recommend(options)
    return Leg(
        from_place_id=from_id,
        to_place_id=to_id,
        options=options,
        recommended=recommended,
        rationale=rationale,
    )
