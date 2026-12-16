"""Discover simple behavioral primitives directly from input/output examples.

The first hypothesis family is exact elementwise affine maps f(x)=a*x+b.
This is intentionally narrow: it tests whether parameters can be inferred from
demonstrations without exposing an operator name or implementation to synthesis.
It is not a general program learner.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Sequence

Example = tuple[Sequence[int], Sequence[int]]


@dataclass(frozen=True)
class AffinePrimitive:
    """An exactly inferred elementwise affine transformation."""

    slope: Fraction
    intercept: Fraction
    observations: int

    def apply(self, values: Sequence[int]) -> tuple[int | Fraction, ...]:
        result = tuple(self.slope * value + self.intercept for value in values)
        return tuple(
            value.numerator if value.denominator == 1 else value
            for value in result
        )

    @property
    def description(self) -> str:
        return f"f(x) = {self.slope}*x + {self.intercept}"


def discover_affine_primitive(
    examples: Sequence[Example],
) -> AffinePrimitive | None:
    """Infer f(x)=a*x+b if every paired observation supports one exact map.

    Requires at least two distinct input values; a single input value cannot
    identify both slope and intercept. All examples must preserve sequence
    length. The learner receives only paired values, not an operator label.
    """
    if not examples:
        return None

    pairs: list[tuple[int, int]] = []
    for raw_x, raw_y in examples:
        x, y = tuple(raw_x), tuple(raw_y)
        if len(x) != len(y):
            return None
        pairs.extend(zip(x, y))

    distinct = {}
    for x, y in pairs:
        if x in distinct and distinct[x] != y:
            return None
        distinct[x] = y
    if len(distinct) < 2:
        return None

    ordered = sorted(distinct.items())
    (x1, y1), (x2, y2) = ordered[0], ordered[1]
    slope = Fraction(y2 - y1, x2 - x1)
    intercept = Fraction(y1) - slope * x1

    if any(slope * x + intercept != y for x, y in pairs):
        return None
    return AffinePrimitive(slope, intercept, len(pairs))


@dataclass(frozen=True)
class PiecewiseAffinePrimitive:
    """A two-region exact affine rule with an inferred input threshold."""

    threshold: Fraction
    left: AffinePrimitive
    right: AffinePrimitive
    observations: int

    def apply(self, values: Sequence[int]) -> tuple[int | Fraction, ...]:
        result = []
        for value in values:
            model = self.left if Fraction(value) <= self.threshold else self.right
            result.extend(model.apply([value]))
        return tuple(result)

    @property
    def description(self) -> str:
        return (
            f"x <= {self.threshold}: {self.left.description}; "
            f"x > {self.threshold}: {self.right.description}"
        )


def discover_piecewise_affine_primitive(
    examples: Sequence[Example],
    *,
    min_points_per_region: int = 3,
) -> PiecewiseAffinePrimitive | None:
    """Infer one input threshold separating two exact affine regimes.

    Values are flattened into scalar input/output pairs. A candidate split
    must leave at least min_points_per_region distinct input values on each
    side. Duplicate inputs with conflicting outputs are rejected. A globally
    affine dataset is not represented as piecewise, avoiding needless
    complexity. This is exact finite-data fitting, not a general learner.
    """
    if min_points_per_region < 2:
        raise ValueError("min_points_per_region must be at least 2")
    if not examples:
        return None

    mapping: dict[int, int] = {}
    observations = 0
    for raw_x, raw_y in examples:
        x, y = tuple(raw_x), tuple(raw_y)
        if len(x) != len(y):
            return None
        observations += len(x)
        for xv, yv in zip(x, y):
            if xv in mapping and mapping[xv] != yv:
                return None
            mapping[xv] = yv

    ordered = sorted(mapping.items())
    if len(ordered) < 2 * min_points_per_region:
        return None
    if discover_affine_primitive(examples) is not None:
        return None

    candidates = []
    for cut in range(min_points_per_region, len(ordered) - min_points_per_region + 1):
        left_pairs, right_pairs = ordered[:cut], ordered[cut:]
        left = discover_affine_primitive([
            ([x for x, _ in left_pairs], [y for _, y in left_pairs])
        ])
        right = discover_affine_primitive([
            ([x for x, _ in right_pairs], [y for _, y in right_pairs])
        ])
        if left is None or right is None:
            continue
        threshold = Fraction(left_pairs[-1][0] + right_pairs[0][0], 2)
        # Prefer the most balanced split; deterministic lower threshold tie-break.
        balance = min(len(left_pairs), len(right_pairs))
        candidates.append((balance, -threshold, threshold, left, right))

    if not candidates:
        return None
    _, _, threshold, left, right = max(candidates, key=lambda item: (item[0], item[1]))
    return PiecewiseAffinePrimitive(threshold, left, right, observations)
