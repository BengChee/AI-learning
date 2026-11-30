"""Eval harness: `python -m evals.run` (oracle plumbing check) or `--live` (real LLM + Nominatim)."""

import argparse
import asyncio
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.config import settings
from app.db import Base
from app.models import geocode_cache  # noqa: F401
from app.pipeline.geocode import haversine_km
from app.pipeline.orchestrate import PipelineResult, run_pipeline
from app.providers.factory import build_llm
from app.providers.geocode_cache import CachedGeocoder
from app.providers.llm import LLMProvider
from app.providers.nominatim import Geocoder, NominatimGeocoder
from evals.metrics import PRF, match_names, pair_set, prf
from evals.oracle import OracleGeocoder, OracleLLM
from evals.recorded import RECORDED_MODEL, RecordedGeocoder, recorded_llm

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "cases.json"
RESULTS = ROOT / "results"
FIXTURES = ROOT / "fixtures"
GEO_RADIUS_KM = 0.5
TARGETS = {"extraction": 0.85, "geocode": 0.85, "merge": 0.85, "schema": 0.98}


def regression_errors(scores: dict[str, float], baseline: dict[str, float]) -> list[str]:
    floors = {
        "extraction_f1": TARGETS["extraction"],
        "geocode_accuracy": TARGETS["geocode"],
        "merge_f1": TARGETS["merge"],
        "schema_valid_rate": TARGETS["schema"],
    }
    return [
        f"{key}: {scores[key]:.6f} is below {max(target, baseline[key]):.6f}"
        for key, target in floors.items()
        if not math.isfinite(scores[key]) or scores[key] + 1e-12 < max(target, baseline[key])
    ]


@dataclass
class Totals:
    tp: int = 0
    fp: int = 0
    fn: int = 0
    geo_ok: int = 0
    geo_total: int = 0
    needs_review: int = 0
    extract_calls: int = 0
    extract_valid: int = 0
    extract_first_try: int = 0
    pred_pairs: set[frozenset[str]] = field(default_factory=set)
    gold_pairs: set[frozenset[str]] = field(default_factory=set)
    tokens: int = 0
    latency_ms: float = 0.0
    errors: list[str] = field(default_factory=list)


def score_case(case: dict[str, Any], result: PipelineResult, totals: Totals) -> None:
    cid = case["id"]
    entry_of: dict[tuple[str, str], str] = {}
    gold_groups: dict[int, list[str]] = {}

    for run in result.sources:
        sid = run.source_id
        gold = [(gi, p) for gi, p in enumerate(case["places"]) if p[sid]]
        names = [[p["name"], p[sid]] for _, p in gold]
        predicted = [g.place.name for g in run.geocoded]
        matches = match_names(predicted, names)

        totals.extract_calls += 1
        totals.extract_valid += 0 if run.extract_failed else 1
        totals.extract_first_try += 1 if run.extract_usage.attempts == 1 else 0
        totals.tp += len(matches)
        totals.fp += len(predicted) - len(matches)
        totals.fn += len(gold) - len(matches)
        totals.errors += [
            f"{cid}/{sid}: missed {gold[gi][1]['name']}"
            for gi in range(len(gold))
            if gi not in matches.values()
        ]
        totals.errors += [
            f"{cid}/{sid}: extra {predicted[pi]}"
            for pi in range(len(predicted))
            if pi not in matches
        ]

        for pi, local in matches.items():
            gi, gold_place = gold[local]
            entry = f"{cid}:{sid}:{gi}"
            entry_of[(sid, predicted[pi])] = entry
            gold_groups.setdefault(gi, []).append(entry)
            geocoded = run.geocoded[pi]
            totals.geo_total += 1
            totals.needs_review += geocoded.status == "needs_review"
            chosen = geocoded.chosen
            if (
                chosen
                and haversine_km(chosen, gold_place["lat"], gold_place["lng"]) <= GEO_RADIUS_KM
            ):
                totals.geo_ok += 1
            else:
                totals.errors.append(
                    f"{cid}/{sid}: geocode {gold_place['name']} -> {geocoded.status}"
                    + (
                        f" ({haversine_km(chosen, gold_place['lat'], gold_place['lng']):.1f} km off)"
                        if chosen
                        else ""
                    )
                )

    predicted_groups = [
        [e for p in m.provenance if (e := entry_of.get((p.source_id, p.name)))]
        for m in result.merged
    ]
    totals.pred_pairs |= pair_set(predicted_groups)
    totals.gold_pairs |= pair_set(list(gold_groups.values()))

    for usage in result.usages:
        totals.tokens += usage.prompt_tokens + usage.completion_tokens
        totals.latency_ms += usage.latency_ms


def summarise(totals: Totals) -> dict[str, float]:
    extraction: PRF = prf(totals.tp, totals.fp, totals.fn)
    merge = prf(
        len(totals.pred_pairs & totals.gold_pairs),
        len(totals.pred_pairs - totals.gold_pairs),
        len(totals.gold_pairs - totals.pred_pairs),
    )
    return {
        "extraction_precision": extraction.precision,
        "extraction_recall": extraction.recall,
        "extraction_f1": extraction.f1,
        "geocode_accuracy": totals.geo_ok / totals.geo_total if totals.geo_total else 0.0,
        "needs_review_rate": totals.needs_review / totals.geo_total if totals.geo_total else 0.0,
        "merge_precision": merge.precision,
        "merge_recall": merge.recall,
        "merge_f1": merge.f1,
        "schema_valid_rate": totals.extract_valid / totals.extract_calls
        if totals.extract_calls
        else 0.0,
        "first_try_valid_rate": totals.extract_first_try / totals.extract_calls
        if totals.extract_calls
        else 0.0,
    }


def render_report(
    label: str, mode: str, cases: int, totals: Totals, scores: dict[str, float]
) -> str:
    def row(name: str, key: str, target: float | None) -> str:
        value = scores[key]
        status = "" if target is None else ("met" if value >= target else "**below target**")
        goal = "" if target is None else f"{target:.2f}"
        return f"| {name} | {value:.3f} | {goal} | {status} |"

    lines = [
        f"# Eval report: {label}",
        "",
        f"- Mode: `{mode}`  |  Itineraries: {cases}  |  Sources: {totals.extract_calls}",
        f"- Tokens: {totals.tokens}  |  LLM latency total: {totals.latency_ms / 1000:.1f}s",
        "",
        "| Metric | Score | Target | Status |",
        "|---|---|---|---|",
        row("Extraction F1", "extraction_f1", TARGETS["extraction"]),
        row("Extraction precision", "extraction_precision", None),
        row("Extraction recall", "extraction_recall", None),
        row("Geocode accuracy (within 500 m)", "geocode_accuracy", TARGETS["geocode"]),
        row("Geocode needs-review rate", "needs_review_rate", None),
        row("Merge pairwise F1", "merge_f1", TARGETS["merge"]),
        row("Merge pairwise precision", "merge_precision", None),
        row("Merge pairwise recall", "merge_recall", None),
        row("Schema-valid rate", "schema_valid_rate", TARGETS["schema"]),
        row("First-try valid rate", "first_try_valid_rate", None),
        "",
    ]
    if mode == "oracle":
        lines += [
            (
                "> Oracle mode answers from the gold labels. It checks the harness plumbing "
                "(everything must be 1.0) and says nothing about model quality."
            ),
            "",
        ]
    lines.append("## Error analysis")
    lines.append("")
    lines += [f"- {e}" for e in totals.errors] or ["- none"]
    return "\n".join(lines) + "\n"


async def evaluate(
    cases: list[dict[str, Any]], mode: str, model: str | None
) -> tuple[Totals, dict[str, float]]:
    totals = Totals()
    llm_shared: LLMProvider | None = None
    geocoder_shared: Geocoder | None = None
    session = None

    if mode == "live":
        config = settings.model_copy(
            update={
                "llm_cache_dir": str(FIXTURES / "llm"),
                **({"llm_model": model} if model else {}),
            }
        )
        llm_shared = build_llm(config)
        from sqlalchemy import create_engine
        from sqlalchemy.orm import Session

        FIXTURES.mkdir(exist_ok=True)
        engine = create_engine(f"sqlite:///{FIXTURES / 'geocode.db'}")
        Base.metadata.create_all(engine)
        session = Session(engine)
        geocoder_shared = CachedGeocoder(NominatimGeocoder(), session)
    elif mode == "recorded":
        llm_shared = recorded_llm(FIXTURES, model or RECORDED_MODEL)
        geocoder_shared = RecordedGeocoder(FIXTURES / "geocode.json")
    elif mode != "oracle":
        raise ValueError(f"Unknown eval mode: {mode}")

    try:
        for case in cases:
            llm = llm_shared or OracleLLM(case)
            geocoder = geocoder_shared or OracleGeocoder(case)
            result = await run_pipeline(case["sources"], llm, geocoder)
            score_case(case, result, totals)
    finally:
        if session:
            session.close()
    return totals, summarise(totals)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--live", action="store_true", help="use the real LLM and Nominatim")
    modes.add_argument(
        "--recorded", action="store_true", help="replay captured responses, no network"
    )
    parser.add_argument(
        "--check", action="store_true", help="fail on any recorded baseline regression"
    )
    parser.add_argument("--model", action="append", help="LLM model name; repeat to compare models")
    parser.add_argument("--limit", type=int, help="only the first N itineraries")
    args = parser.parse_args()
    if args.check and (not args.recorded or args.limit is not None):
        parser.error("--check requires --recorded and the full dataset (no --limit)")

    cases = json.loads(DATA.read_text(encoding="utf-8"))["cases"][: args.limit]
    mode = "live" if args.live else "recorded" if args.recorded else "oracle"
    RESULTS.mkdir(exist_ok=True)
    for model in (args.model or [None]) if mode != "oracle" else [None]:
        label = model or (
            "oracle"
            if mode == "oracle"
            else RECORDED_MODEL
            if mode == "recorded"
            else settings.llm_model
        )
        totals, scores = asyncio.run(evaluate(cases, mode, model))
        report = render_report(label, mode, len(cases), totals, scores)
        prefix = "recorded-" if mode == "recorded" else ""
        out = RESULTS / f"{prefix}{re.sub(r'[^A-Za-z0-9._-]+', '_', label)}.md"
        out.write_text(report, encoding="utf-8")
        print(
            f"{label}: F1={scores['extraction_f1']:.2f} geo={scores['geocode_accuracy']:.2f} "
            f"merge={scores['merge_f1']:.2f} valid={scores['schema_valid_rate']:.2f} -> {out}"
        )
        if args.check:
            baseline = json.loads((RESULTS / "recorded-baseline.json").read_text("utf-8"))
            errors = regression_errors(scores, baseline)
            if errors:
                raise SystemExit("Evaluation regression:\n" + "\n".join(errors))


if __name__ == "__main__":
    main()
