from dataclasses import dataclass, field

from app.pipeline.extract import extract_places
from app.pipeline.geocode import GeocodedPlace, geocode_place
from app.pipeline.merge import Adjudication, MergedPlace, SourcedPlace, merge_places
from app.providers.llm import LLMCallTrace, LLMError, LLMProvider, Usage
from app.providers.nominatim import GeoCandidate, Geocoder
from app.schemas.place import ExtractionResult


@dataclass
class SourceRun:
    source_id: str
    geocoded: list[GeocodedPlace] = field(default_factory=list)
    extract_usage: Usage = field(default_factory=lambda: Usage(attempts=0))
    extract_failed: bool = False
    extract_error: str | None = None
    extract_trace: LLMCallTrace | None = None
    extraction: ExtractionResult | None = None


@dataclass
class PipelineResult:
    sources: list[SourceRun]
    merged: list[MergedPlace]
    merge_llm_calls: int
    usages: list[Usage]
    adjudications: list[Adjudication] = field(default_factory=list)


async def run_pipeline(
    sources: dict[str, str],
    llm: LLMProvider,
    geocoder: Geocoder,
    country_code: str | None = None,
    region: str | None = None,
) -> PipelineResult:
    """Extract -> geocode -> merge. One failed source does not abort the others."""
    runs: list[SourceRun] = []
    sourced: list[SourcedPlace] = []
    usages: list[Usage] = []

    for source_id, text in sources.items():
        run = SourceRun(source_id=source_id)
        runs.append(run)
        try:
            extraction = await extract_places(text, llm)
        except LLMError as err:
            run.extract_failed = True
            run.extract_error = str(err)
            run.extract_trace = err.trace
            continue
        run.extract_usage = extraction.usage
        run.extract_trace = extraction.trace
        run.extraction = extraction.value
        usages.append(extraction.usage)

        # Resolved stops in the same source help disambiguate later ones ("Central Station").
        neighbours: list[GeoCandidate] = []
        for place in extraction.value.places:
            geocoded = await geocode_place(place, geocoder, country_code, neighbours, region)
            run.geocoded.append(geocoded)
            sourced.append(SourcedPlace(source_id=source_id, geocoded=geocoded))
            if geocoded.status == "ok" and geocoded.chosen is not None:
                neighbours.append(geocoded.chosen)

    merge = await merge_places(sourced, llm)
    usages.extend(merge.usages)
    return PipelineResult(
        sources=runs,
        merged=merge.places,
        merge_llm_calls=merge.llm_calls,
        usages=usages,
        adjudications=merge.adjudications,
    )
