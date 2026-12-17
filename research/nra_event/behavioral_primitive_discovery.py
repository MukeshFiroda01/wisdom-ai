"""Bounded behavioural primitive discovery from input/output observations.

This is a narrow first step beyond a fixed operator DSL: infer an executable
integer function from observations. The search family is bounded and explicit.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence


@dataclass(frozen=True)
class AffinePrimitive:
    """Elementwise integer primitive f(x) = multiplier*x + offset."""

    multiplier: int
    offset: int

    def __call__(self, value: int) -> int:
        return self.multiplier * value + self.offset

    def apply(self, values: Iterable[int]) -> tuple[int, ...]:
        return tuple(self(value) for value in values)

    @property
    def description(self) -> str:
        return "f(x)={0}*x+({1})".format(self.multiplier, self.offset)


def discover_affine_primitive(
    examples: Sequence[tuple[int, int]],
    *,
    coefficient_bound: int = 32,
) -> AffinePrimitive:
    """Infer the unique bounded integer-affine rule fitting all examples."""
    if coefficient_bound < 0:
        raise ValueError("coefficient_bound must be non-negative")
    if len(examples) < 2:
        raise ValueError("at least two observations are required")
    normalized = tuple((int(x), int(y)) for x, y in examples)
    if len({x for x, _ in normalized}) < 2:
        raise ValueError("observations must contain at least two distinct inputs")

    matches = [
        AffinePrimitive(a, b)
        for a in range(-coefficient_bound, coefficient_bound + 1)
        for b in range(-coefficient_bound, coefficient_bound + 1)
        if all(a * x + b == y for x, y in normalized)
    ]
    if not matches:
        raise ValueError("no bounded integer-affine primitive fits the observations")
    if len(matches) != 1:
        raise ValueError("observations do not identify a unique primitive")
    return matches[0]


def compose_affine_primitives(
    first: AffinePrimitive, second: AffinePrimitive
) -> AffinePrimitive:
    """Return second(first(x)) as one executable affine primitive."""
    return AffinePrimitive(
        multiplier=second.multiplier * first.multiplier,
        offset=second.multiplier * first.offset + second.offset,
    )


def verify_primitive(
    primitive: AffinePrimitive, examples: Sequence[tuple[int, int]]
) -> bool:
    """Exact verification against every supplied input/output observation."""
    return bool(examples) and all(primitive(x) == y for x, y in examples)
