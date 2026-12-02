import difflib
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel

from app.pipeline.geocode import GeocodedPlace, distance_km
from app.pipeline.prompts import SAME_PLACE_SYSTEM
from app.providers.llm import LLMCallTrace, LLMError, LLMProvider, Usage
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


def normalize(name: str) -> str:
    text = unicodedata.normalize("NFKD", name).casefold()
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w\s]", " ", text).split())


def name_similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, normalize(a), normalize(b)).ratio()


Decision = Literal["same", "different", "ask"]


@dataclass(frozen=True)
class PlaceDescription:
    """What the same-place rules compare: a name plus optional city, country and coordinates."""

    name: str
    city: str | None = None
    country: str | None = None
    lat: float | None = None
    lng: float | None = None

    @classmethod
    def from_sourced(cls, sourced: SourcedPlace) -> "PlaceDescription":
        place, chosen = sourced.geocoded.place, sourced.geocoded.chosen
        return cls(
            name=place.name,
            city=place.city,
            country=place.country,
            lat=chosen.lat if chosen else None,
            lng=chosen.lng if chosen else None,
        )

    @property
    def is_located(self) -> bool:
        return self.lat is not None and self.lng is not None


@dataclass(frozen=True)
class SamePlaceCheck:
    same: bool
    usage: Usage | None = None
    reason: str = ""
    error: str | None = None
    trace: LLMCallTrace | None = None


@dataclass(frozen=True)
class Adjudication:
    """One borderline pair the model was asked about, kept for the run trace."""

    a: PlaceDescription
    b: PlaceDescription
    check: SamePlaceCheck


@dataclass
class MergeResult:
    places: list[MergedPlace]
    llm_calls: int = 0
    usages: list[Usage] = field(default_factory=list)
    adjudications: list[Adjudication] = field(default_factory=list)


def classify_pair(a: PlaceDescription, b: PlaceDescription) -> Decision:
    """Rule-based verdict; "ask" means the pair is borderline and needs adjudication."""
    similarity = name_similarity(a.name, b.name)

    if a.lat is None or a.lng is None or b.lat is None or b.lng is None:
        if not _cities_compatible(a.city, b.city):
            return "different"
        if similarity >= NAME_WITHOUT_COORDS:
            return "same"
        return "ask" if similarity >= NAME_WITHOUT_COORDS_BORDERLINE else "different"

    km = distance_km(a.lat, a.lng, b.lat, b.lng)
    if km <= CLOSE_KM:
        return "same" if similarity >= NAME_DUPLICATE else "ask"
    if km <= NEAR_KM and similarity >= NAME_NEAR_ONLY:
        return "ask"
    # Far apart: identical names are chains or namesakes, not duplicates.
    return "different"


def _cities_compatible(a: str | None, b: str | None) -> bool:
    return not a or not b or normalize(a) == normalize(b)


def _describe(place: PlaceDescription) -> str:
    where = f"{place.lat:.4f},{place.lng:.4f}" if place.is_located else "unknown coordinates"
    return f"{place.name} (city: {place.city or '?'}, country: {place.country or '?'}, {where})"


async def adjudicate(a: PlaceDescription, b: PlaceDescription, llm: LLMProvider) -> SamePlaceCheck:
    """Ask the model about a borderline pair. When it cannot decide, do not merge."""
    user = f"A: {_describe(a)}\nB: {_describe(b)}"
    try:
        verdict = await llm.structured(SAME_PLACE_SYSTEM, user, SamePlaceVerdict)
    except LLMError as err:
        return SamePlaceCheck(same=False, error=str(err), trace=err.trace)
    return SamePlaceCheck(
        same=verdict.value.same,
        usage=verdict.usage,
        reason=verdict.value.reason,
        trace=verdict.trace,
    )


async def is_same_place(
    a: PlaceDescription, b: PlaceDescription, llm: LLMProvider
) -> SamePlaceCheck:
    decision = classify_pair(a, b)
    if decision == "ask":
        return await adjudicate(a, b, llm)
    return SamePlaceCheck(same=decision == "same")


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
            item_description = PlaceDescription.from_sourced(item)
            decisions = [
                classify_pair(PlaceDescription.from_sourced(m), item_description) for m in cluster
            ]
            if "same" in decisions:
                same = True
            elif "ask" in decisions:
                borderline = cluster[decisions.index("ask")]
                borderline_description = PlaceDescription.from_sourced(borderline)
                check = await adjudicate(borderline_description, item_description, llm)
                result.adjudications.append(
                    Adjudication(a=borderline_description, b=item_description, check=check)
                )
                if check.usage is not None:
                    result.llm_calls += 1
                    result.usages.append(check.usage)
                same = check.same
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
