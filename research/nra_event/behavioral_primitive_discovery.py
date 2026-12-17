"""Bounded behavioural primitive discovery from input/output observations.

This is a narrow first step beyond a fixed operator DSL: infer an executable
integer function from observations. The search family is bounded and explicit.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence


def _require_integer(value: object, name: str) -> int:
    """Accept Python integers only; bool is deliberately excluded."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("observations and {0} must contain integers; booleans/coercion are not allowed".format(name))
    return value


def _normalize_examples(
    examples: Sequence[tuple[int, int]], *, allow_empty: bool = False
) -> tuple[tuple[int, int], ...]:
    """Validate observation structure and reject implicit numeric coercion."""
    try:
        items = tuple(examples)
    except TypeError as exc:
        raise TypeError("examples must be an iterable of input/output pairs") from exc
    if not items and not allow_empty:
        raise ValueError("at least one observation is required")
    normalized = []
    for pair in items:
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise ValueError("each observation must be a two-item tuple or list")
        x = _require_integer(pair[0], "input")
        y = _require_integer(pair[1], "output")
        normalized.append((x, y))
    return tuple(normalized)


@dataclass(frozen=True)
class AffinePrimitive:
    """Elementwise integer primitive f(x) = multiplier*x + offset."""

    multiplier: int
    offset: int

    def __post_init__(self) -> None:
        _require_integer(self.multiplier, "multiplier")
        _require_integer(self.offset, "offset")

    def __call__(self, value: int) -> int:
        value = _require_integer(value, "value")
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
    coefficient_bound = _require_integer(coefficient_bound, "coefficient_bound")
    if coefficient_bound < 0:
        raise ValueError("coefficient_bound must be non-negative")
    normalized = _normalize_examples(examples)
    if len(normalized) < 2:
        raise ValueError("at least two observations are required")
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
    if not isinstance(first, AffinePrimitive) or not isinstance(second, AffinePrimitive):
        raise TypeError("both operands must be AffinePrimitive instances")
    return AffinePrimitive(
        multiplier=second.multiplier * first.multiplier,
        offset=second.multiplier * first.offset + second.offset,
    )


def verify_primitive(
    primitive: AffinePrimitive, examples: Sequence[tuple[int, int]]
) -> bool:
    """Exact verification against every supplied input/output observation."""
    if not isinstance(primitive, AffinePrimitive):
        raise TypeError("primitive must be an AffinePrimitive instance")
    normalized = _normalize_examples(examples, allow_empty=True)
    return bool(normalized) and all(primitive(x) == y for x, y in normalized)
