import json
from pathlib import Path
from typing import Any

import pytest

from evals.metrics import match_names, pairwise_prf, prf
from evals.recorded import MissingRecordingError, NoNetworkBackend, RecordedGeocoder
from evals.run import DATA, evaluate, regression_errors


def test_prf_handles_empty_and_partial() -> None:
    assert prf(0, 0, 0).f1 == 1.0
    result = prf(3, 1, 1)
    assert (result.precision, result.recall) == (0.75, 0.75)
    assert prf(0, 2, 2).f1 == 0.0


def test_match_names_is_one_to_one_and_uses_aliases() -> None:
    gold = [["Eiffel Tower", "Tour Eiffel"], ["Louvre Museum", "Le Louvre"]]
    matches = match_names(["Tour Eiffel", "Louvre", "Totally Unrelated"], gold)
    assert matches == {0: 0, 1: 1}


def test_pairwise_prf_counts_wrong_merges_and_misses() -> None:
    gold = [["a1", "b1"], ["a2", "b2"]]
    perfect = pairwise_prf([["a1", "b1"], ["a2", "b2"]], gold)
    assert perfect.f1 == 1.0
    never_merged = pairwise_prf([["a1"], ["b1"], ["a2"], ["b2"]], gold)
    assert never_merged.recall == 0.0
    over_merged = pairwise_prf([["a1", "b1", "a2", "b2"]], gold)
    assert over_merged.recall == 1.0 and over_merged.precision < 1.0


CASES: list[dict[str, Any]] = json.loads(DATA.read_text(encoding="utf-8"))["cases"]


def test_dataset_is_well_formed() -> None:
    assert 15 <= len(CASES) <= 25
    for case in CASES:
        for place in case["places"]:
            assert place["a"] or place["b"], place["name"]
            for sid in ("a", "b"):
                if place[sid]:
                    assert place[sid] in case["sources"][sid], (case["id"], place[sid])
            assert -90 <= place["lat"] <= 90 and -180 <= place["lng"] <= 180


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
async def test_oracle_run_scores_perfectly(case: dict[str, Any]) -> None:
    _, scores = await evaluate([case], "oracle", None)
    assert scores["extraction_f1"] == 1.0
    assert scores["geocode_accuracy"] == 1.0
    assert scores["merge_f1"] == 1.0


async def test_missing_recordings_never_use_network(tmp_path: Path) -> None:
    with pytest.raises(MissingRecordingError):
        await NoNetworkBackend("unknown").complete([])
    path = tmp_path / "geocode.json"
    path.write_text("{}", encoding="utf-8")
    with pytest.raises(MissingRecordingError):
        await RecordedGeocoder(path).search("missing")


async def test_recorded_eval_is_not_the_gold_answer_oracle() -> None:
    totals, scores = await evaluate(CASES, "recorded", None)
    assert totals.tokens > 0
    assert scores["extraction_f1"] < 1
    assert totals.needs_review > 0
    assert not any("Nishiki Market -> ok" in e or "West Lake -> ok" in e for e in totals.errors)


def test_regression_gate_rejects_small_drops_and_invalid_scores() -> None:
    baseline = {
        "extraction_f1": 0.95,
        "geocode_accuracy": 0.9,
        "merge_f1": 0.92,
        "schema_valid_rate": 1.0,
    }
    assert regression_errors(baseline, baseline) == []
    assert regression_errors({**baseline, "merge_f1": 0.919}, baseline)
    assert regression_errors({**baseline, "merge_f1": float("nan")}, baseline)
