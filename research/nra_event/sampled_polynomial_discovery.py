"""Seeded sampled-consensus polynomial discovery for small noisy datasets.

Unlike exhaustive robust discovery, this explores a bounded number of randomly
selected interpolation subsets. It is approximate: a missed clean subset can
cause abstention or a wrong candidate, so callers must verify independently.
"""
from __future__ import annotations

import random
from fractions import Fraction
from typing import Sequence

from research.nra_event.behavioral_polynomial_discovery import (
    PolynomialPrimitive,
    _observations,
    _solve_square,
)
from research.nra_event.robust_polynomial_discovery import RobustDiscoveryResult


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
    """
    for name, value, minimum in (
        ("max_degree", max_degree, 0),
        ("coefficient_bound", coefficient_bound, 0),
        ("tolerance", tolerance, 0),
        ("candidate_budget", candidate_budget, 1),
        ("seed", seed, 0),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
            raise ValueError(f"{name} must be an integer >= {minimum}")
    rows = _observations(examples)
    width = max_degree + 1
    if len(rows) < width:
        raise ValueError("insufficient observations for candidate generation")
    required = width if min_inliers is None else min_inliers
    if isinstance(required, bool) or not isinstance(required, int) or not width <= required <= len(rows):
        raise ValueError("min_inliers must be between max_degree+1 and observation count")

    rng = random.Random(seed)
    seen: set[tuple[int, ...]] = set()
    candidates: dict[tuple[int, ...], tuple[int, int]] = {}
    attempts = min(candidate_budget, 10 * candidate_budget)
    while len(seen) < attempts and len(seen) < _comb(len(rows), width):
        indices = tuple(sorted(rng.sample(range(len(rows)), width)))
        if indices in seen:
            continue
        seen.add(indices)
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
        raise ValueError("no sampled candidate reaches the required consensus")
    best_score = max(score[0] for score in candidates.values())
    best = [coeffs for coeffs, score in candidates.items() if score[0] == best_score]
    if len(best) != 1:
        raise ValueError("ambiguous sampled maximum-consensus candidates; abstaining")
    coefficients = best[0]
    inliers, max_residual = candidates[coefficients]
    return RobustDiscoveryResult(
        primitive=PolynomialPrimitive(coefficients),
        inlier_count=inliers,
        observation_count=len(rows),
        max_inlier_residual=max_residual,
        coefficients=coefficients,
    )


def _comb(n: int, k: int) -> int:
    result = 1
    for value in range(1, k + 1):
        result = result * (n - value + 1) // value
    return result
