import difflib
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel

from app.pipeline.geocode import GeocodedPlace, haversine_km
from app.pipeline.prompts import SAME_PLACE_SYSTEM
from app.providers.llm import LLMError, LLMProvider, Usage
from app.providers.nominatim import GeoCandidate

# Same-place thresholds. Untuned starting points; the Task 7 eval is what tunes them.
CLOSE_KM = 0.5
NEAR_KM = 2.0
NAME_DUPLICATE = 0.6
NAME_NEAR_ONLY = 0.85
NAME_WITHOUT_COORDS = 0.9
NAME_WITHOUT_COORDS_BORDERLINE = 0.6


class SourcedPlace(BaseModel):
    source_id: str
    geocoded: GeocodedPlace


class Provenance(BaseModel):
    source_id: str
    name: str
    mention: str = ""
    day: int | None = None


class MergedPlace(BaseModel):
    name: str
    status: Literal["ok", "needs_review", "not_found"]
    chosen: GeoCandidate | None = None
    candidates: list[GeoCandidate] = []
    provenance: list[Provenance]
    day_conflict: bool = False


class SamePlaceVerdict(BaseModel):
    same: bool
    reason: str = ""


@dataclass
class MergeResult:
    places: list[MergedPlace]
    llm_calls: int = 0
    usages: list[Usage] = field(default_factory=list)


def normalize(name: str) -> str:
    text = unicodedata.normalize("NFKD", name).casefold()
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w\s]", " ", text).split())


def name_similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, normalize(a), normalize(b)).ratio()


Decision = Literal["same", "different", "ask"]


def _decide(a: SourcedPlace, b: SourcedPlace) -> Decision:
    pa, pb = a.geocoded.place, b.geocoded.place
    sim = name_similarity(pa.name, pb.name)
    ca, cb = a.geocoded.chosen, b.geocoded.chosen

    if ca is None or cb is None:
        if not _cities_compatible(pa.city, pb.city):
            return "different"
        if sim >= NAME_WITHOUT_COORDS:
            return "same"
        return "ask" if sim >= NAME_WITHOUT_COORDS_BORDERLINE else "different"

    km = haversine_km(ca, cb.lat, cb.lng)
    if km <= CLOSE_KM:
        return "same" if sim >= NAME_DUPLICATE else "ask"
    if km <= NEAR_KM and sim >= NAME_NEAR_ONLY:
        return "ask"
    # Far apart: identical names are chains or namesakes, not duplicates.
    return "different"


def _cities_compatible(a: str | None, b: str | None) -> bool:
    return not a or not b or normalize(a) == normalize(b)


async def _adjudicate(
    a: SourcedPlace, b: SourcedPlace, llm: LLMProvider, result: MergeResult
) -> bool:
    def describe(s: SourcedPlace) -> str:
        p, c = s.geocoded.place, s.geocoded.chosen
        where = f"{c.lat:.4f},{c.lng:.4f}" if c else "unknown coordinates"
        return f"{p.name} (city: {p.city or '?'}, country: {p.country or '?'}, {where})"

    user = f"A: {describe(a)}\nB: {describe(b)}"
    try:
        verdict = await llm.structured(SAME_PLACE_SYSTEM, user, SamePlaceVerdict)
    except LLMError:
        return False  # when the model cannot decide, do not merge
    result.llm_calls += 1
    result.usages.append(verdict.usage)
    return verdict.value.same


def _build(cluster: list[SourcedPlace]) -> MergedPlace:
    best = max(cluster, key=lambda s: s.geocoded.place.confidence)
    located = next((s for s in [best, *cluster] if s.geocoded.chosen is not None), None)
    source_for_geo = located or best
    provenance = [
        Provenance(
            source_id=s.source_id,
            name=s.geocoded.place.name,
            mention=s.geocoded.place.mention,
            day=s.geocoded.place.day,
        )
        for s in cluster
    ]
    days = {p.day for p in provenance if p.day is not None}
    return MergedPlace(
        name=best.geocoded.place.name,
        status=source_for_geo.geocoded.status,
        chosen=source_for_geo.geocoded.chosen,
        candidates=source_for_geo.geocoded.candidates,
        provenance=provenance,
        day_conflict=len(days) > 1,
    )


async def merge_places(places: list[SourcedPlace], llm: LLMProvider) -> MergeResult:
    """Stage 4: cluster the same place across sources. Never merges two entries of one source."""
    result = MergeResult(places=[])
    clusters: list[list[SourcedPlace]] = []

    for item in places:
        target: list[SourcedPlace] | None = None
        for cluster in clusters:
            if any(m.source_id == item.source_id for m in cluster):
                continue
            decisions = [_decide(m, item) for m in cluster]
            if "same" in decisions:
                same = True
            elif "ask" in decisions:
                same = await _adjudicate(cluster[decisions.index("ask")], item, llm, result)
            else:
                same = False
            if same:
                target = cluster
                break
        if target is None:
            clusters.append([item])
        else:
            target.append(item)

    result.places = [_build(c) for c in clusters]
    return result
