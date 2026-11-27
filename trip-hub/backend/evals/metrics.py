"""Pure metric functions for the eval harness (no I/O, no network)."""

from dataclasses import dataclass
from itertools import combinations

from app.pipeline.merge import name_similarity

MATCH_THRESHOLD = 0.7


@dataclass(frozen=True)
class PRF:
    precision: float
    recall: float
    f1: float


def prf(tp: int, fp: int, fn: int) -> PRF:
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return PRF(precision, recall, f1)


def match_names(predicted: list[str], gold: list[list[str]]) -> dict[int, int]:
    """Greedy one-to-one match of predicted names to gold places.

    Each gold place has several acceptable spellings; a prediction matches the best of them.
    Returns {predicted index: gold index}.
    """
    scored = sorted(
        (
            (max(name_similarity(p, g) for g in names), pi, gi)
            for pi, p in enumerate(predicted)
            for gi, names in enumerate(gold)
        ),
        reverse=True,
    )
    matches: dict[int, int] = {}
    used_gold: set[int] = set()
    for score, pi, gi in scored:
        if score < MATCH_THRESHOLD:
            break
        if pi not in matches and gi not in used_gold:
            matches[pi] = gi
            used_gold.add(gi)
    return matches


def pair_set(groups: list[list[str]]) -> set[frozenset[str]]:
    return {frozenset(pair) for group in groups for pair in combinations(group, 2)}


def pairwise_prf(predicted: list[list[str]], gold: list[list[str]]) -> PRF:
    """Pairwise clustering metric: did we group exactly the pairs the gold groups?"""
    p, g = pair_set(predicted), pair_set(gold)
    return prf(len(p & g), len(p - g), len(g - p))
