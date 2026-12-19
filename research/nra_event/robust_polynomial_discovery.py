"""Robust bounded polynomial discovery with explicit tolerance and abstention.

Enumerates interpolation candidates from subsets, scores consensus on all
provided observations, and abstains on tied best hypotheses. This is intended
for small, bounded observation sets; it is not a scalable general learner.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from fractions import Fraction
from typing import Sequence

from research.nra_event.behavioral_polynomial_discovery import (
    PolynomialPrimitive,
    _observations,
    _solve_square,
)


class DiscoveryAbstentionError(ValueError):
    """Valid input produced no unique acceptable hypothesis."""


@dataclass(frozen=True)
class RobustDiscoveryResult:
    primitive: PolynomialPrimitive
    inlier_count: int
    observation_count: int
    max_inlier_residual: int
    coefficients: tuple[int, ...]


def discover_robust_polynomial_primitive(
    examples: Sequence[tuple[int, int]],
    *,
    max_degree: int = 3,
    coefficient_bound: int = 10_000,
    tolerance: int = 1,
    min_inliers: int | None = None,
) -> RobustDiscoveryResult:
    """Find a unique maximum-consensus integer polynomial or abstain.

    Candidate polynomials are interpolated from max_degree+1 point subsets.
    An observation is an inlier when absolute prediction error is <= tolerance.
    Ties between distinct maximum-consensus candidates raise ValueError.
    """
    if isinstance(max_degree, bool) or not isinstance(max_degree, int) or max_degree < 0:
        raise ValueError("max_degree must be a non-negative integer")
    if isinstance(coefficient_bound, bool) or not isinstance(coefficient_bound, int) or coefficient_bound < 0:
        raise ValueError("coefficient_bound must be a non-negative integer")
    if isinstance(tolerance, bool) or not isinstance(tolerance, int) or tolerance < 0:
        raise ValueError("tolerance must be a non-negative integer")
    rows = _observations(examples)
    width = max_degree + 1
    if len(rows) < width:
        raise ValueError("insufficient observations for candidate generation")
    required = width if min_inliers is None else min_inliers
    if isinstance(required, bool) or not isinstance(required, int) or not width <= required <= len(rows):
        raise ValueError("min_inliers must be between max_degree+1 and observation count")

    candidates: dict[tuple[int, ...], tuple[int, int]] = {}
    for subset in combinations(rows, width):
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
        raise DiscoveryAbstentionError("no candidate reaches the required consensus")
    best_score = max(score[0] for score in candidates.values())
    best = [coeffs for coeffs, score in candidates.items() if score[0] == best_score]
    if len(best) != 1:
        raise DiscoveryAbstentionError("ambiguous maximum-consensus candidates; abstaining")
    coefficients = best[0]
    inliers, max_residual = candidates[coefficients]
    return RobustDiscoveryResult(
        primitive=PolynomialPrimitive(coefficients),
        inlier_count=inliers,
        observation_count=len(rows),
        max_inlier_residual=max_residual,
        coefficients=coefficients,
    )
