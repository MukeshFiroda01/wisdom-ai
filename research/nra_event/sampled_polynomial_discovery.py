""""Seeded sampled-consensus polynomial discovery for small noisy datasets.

Unlike exhaustive robust discovery, this explores a bounded number of randomly
selected interpolation subsets. It is approximate: a missed clean subset can
cause abstention or a wrong candidate, so callers must verify independently.
"""
from __future__ import annotations

import itertools
import random
from fractions import Fraction
from typing import Iterator, Sequence

from research.nra_event.behavioral_polynomial_discovery import (
    PolynomialPrimitive,
    _observations,
    _solve_square,
)
from research.nra_event.robust_polynomial_discovery import (
    DiscoveryAbstentionError,
    RobustDiscoveryResult,
)


def discover_sampled_polynomial_primitive(
    examples: Sequence[tuple[int, int]],
    *,
    max_degree: int = 3,
    coefficient_bound: int = 10_000,
    tolerance: int = 1,
    min_inliers: int | None = None,
    candidate_budget: int = 64,
    seed: int = 0,
) -> RobustDiscoveryResult:
    """Sample at most candidate_budget subsets and return a unique best sample.

    Uniqueness is only among sampled hypotheses, not the full hypothesis space.
    Subsets are sampled without replacement using combinatorial ranks, avoiding
    rejection-sampling slowdown and fixed-width range limits.
    """
    for name, value, minimum in (
        ("max_degree", max_degree, 0),
        ("coefficient_bound", coefficient_bound, 0),
        ("tolerance", tolerance, 0),
        ("candidate_budget", candidate_budget, 1),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
            raise ValueError(f"{name} must be an integer >= {minimum}")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    rows = _observations(examples)
    width = max_degree + 1
    if len(rows) < width:
        raise ValueError("insufficient observations for candidate generation")
    required = width if min_inliers is None else min_inliers
    if isinstance(required, bool) or not isinstance(required, int) or not width <= required <= len(rows):
        raise ValueError("min_inliers must be between max_degree+1 and observation count")

    total_subsets = _comb(len(rows), width)
    target = min(candidate_budget, total_subsets)
    if target == total_subsets:
        subset_indices: Iterator[tuple[int, ...]] = itertools.combinations(range(len(rows)), width)
    else:
        subset_indices = _sample_unique_subsets(len(rows), width, target, seed)

    candidates: dict[tuple[int, ...], tuple[int, int]] = {}
    for indices in subset_indices:
        subset = [rows[index] for index in indices]
        matrix = [[Fraction(x) ** power for power in range(width)] for x, _ in subset]
        values = [Fraction(y) for _, y in subset]
        try:
            rational = _solve_square(matrix, values)
        except ValueError:
            continue
        if any(value.denominator != 1 for value in rational):
            continue
        coefficients = [int(value) for value in rational]
        while len(coefficients) > 1 and coefficients[-1] == 0:
            coefficients.pop()
        if any(abs(value) > coefficient_bound for value in coefficients):
            continue
        primitive = PolynomialPrimitive(tuple(coefficients))
        residuals = [abs(primitive(x) - y) for x, y in rows]
        inliers = sum(residual <= tolerance for residual in residuals)
        if inliers >= required:
            candidates[primitive.coefficients] = (
                inliers,
                max((residual for residual in residuals if residual <= tolerance), default=0),
            )

    if not candidates:
        raise DiscoveryAbstentionError("no sampled candidate reaches the required consensus")
    best_score = max(score[0] for score in candidates.values())
    best = [coeffs for coeffs, score in candidates.items() if score[0] == best_score]
    if len(best) != 1:
        raise DiscoveryAbstentionError("ambiguous sampled maximum-consensus candidates; abstaining")
    coefficients = best[0]
    inliers, max_residual = candidates[coefficients]
    return RobustDiscoveryResult(
        primitive=PolynomialPrimitive(coefficients),
        inlier_count=inliers,
        observation_count=len(rows),
        max_inlier_residual=max_residual,
        coefficients=coefficients,
    )


def _sample_unique_subsets(
    population: int, width: int, target: int, seed: int
) -> Iterator[tuple[int, ...]]:
    """Draw unique combination ranks with Floyd's algorithm, then unrank them.

    Floyd's algorithm uses O(target) storage and randrange, so it also supports
    combination spaces larger than Python's maximum range length.
    """
    total = _comb(population, width)
    if not 0 <= target <= total:
        raise ValueError("target must be between zero and the number of subsets")
    rng = random.Random(seed)
    selected: set[int] = set()
    ranks: list[int] = []
    for upper in range(total - target, total):
        candidate = rng.randrange(upper + 1)
        rank = upper if candidate in selected else candidate
        selected.add(rank)
        ranks.append(rank)
    for rank in ranks:
        yield _unrank_combination(population, width, rank)


def _unrank_combination(population: int, width: int, rank: int) -> tuple[int, ...]:
    """Map a zero-based lexicographic rank to one combination without enumeration."""
    total = _comb(population, width)
    if not 0 <= width <= population or not 0 <= rank < total:
        raise ValueError("combination rank or dimensions out of range")
    result: list[int] = []
    next_value = 0
    for position in range(width):
        remaining = width - position - 1
        for candidate in range(next_value, population - remaining):
            block = _comb(population - candidate - 1, remaining)
            if rank < block:
                result.append(candidate)
                next_value = candidate + 1
                break
            rank -= block
    return tuple(result)


def _comb(n: int, k: int) -> int:
    if k < 0 or k > n:
        return 0
    k = min(k, n - k)
    result = 1
    for value in range(1, k + 1):
        result = result * (n - value + 1) // value
    return result
