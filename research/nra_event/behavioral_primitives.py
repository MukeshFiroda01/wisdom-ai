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
