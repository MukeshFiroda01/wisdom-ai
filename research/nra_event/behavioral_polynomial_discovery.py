"""Bounded polynomial primitive discovery from integer I/O observations.

The hypothesis class is explicit: univariate integer-coefficient polynomials
up to a caller-selected degree. This is a controlled discovery family, not
open-ended program synthesis.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable, Sequence


def _integer(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("{0} must be an integer (booleans and coercion are rejected)".format(label))
    return value


def _observations(examples: Sequence[tuple[int, int]]) -> tuple[tuple[int, int], ...]:
    try:
        rows = tuple(examples)
    except TypeError as exc:
        raise TypeError("examples must be iterable input/output pairs") from exc
    if not rows:
        raise ValueError("at least one observation is required")
    normalized = []
    for row in rows:
        if not isinstance(row, (tuple, list)) or len(row) != 2:
            raise ValueError("each observation must be a two-item tuple or list")
        normalized.append((_integer(row[0], "input"), _integer(row[1], "output")))
    if len({x for x, _ in normalized}) != len(normalized):
        raise ValueError("input observations must be distinct")
    return tuple(normalized)


@dataclass(frozen=True)
class PolynomialPrimitive:
    """Integer polynomial; coefficients are ordered from constant upward."""

    coefficients: tuple[int, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.coefficients, tuple) or not self.coefficients:
            raise ValueError("coefficients must be a non-empty tuple")
        for coefficient in self.coefficients:
            _integer(coefficient, "coefficient")
        if len(self.coefficients) > 1 and self.coefficients[-1] == 0:
            raise ValueError("polynomial representation must have no trailing zero coefficient")

    def __call__(self, value: int) -> int:
        value = _integer(value, "value")
        result = 0
        for coefficient in reversed(self.coefficients):
            result = result * value + coefficient
        return result

    @property
    def degree(self) -> int:
        return len(self.coefficients) - 1

    def apply(self, values: Iterable[int]) -> tuple[int, ...]:
        return tuple(self(value) for value in values)


@dataclass(frozen=True)
class PrimitivePipeline:
    """An ordered composition; components execute from first to last."""

    primitives: tuple[PolynomialPrimitive, ...]

    def __post_init__(self) -> None:
        if not self.primitives or any(
            not isinstance(item, PolynomialPrimitive) for item in self.primitives
        ):
            raise ValueError("pipeline requires at least one polynomial primitive")

    def __call__(self, value: int) -> int:
        result = _integer(value, "value")
        for primitive in self.primitives:
            result = primitive(result)
        return result


def _solve_square(matrix: list[list[Fraction]], values: list[Fraction]) -> list[Fraction]:
    """Solve a nonsingular square system with exact rational Gauss-Jordan."""
    size = len(values)
    augmented = [list(matrix[row]) + [values[row]] for row in range(size)]
    for column in range(size):
        pivot = next((row for row in range(column, size) if augmented[row][column]), None)
        if pivot is None:
            raise ValueError("observations do not determine a unique polynomial")
        augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
        divisor = augmented[column][column]
        augmented[column] = [item / divisor for item in augmented[column]]
        for row in range(size):
            if row == column:
                continue
            factor = augmented[row][column]
            if factor:
                augmented[row] = [
                    augmented[row][index] - factor * augmented[column][index]
                    for index in range(size + 1)
                ]
    return [augmented[row][-1] for row in range(size)]


def discover_polynomial_primitive(
    examples: Sequence[tuple[int, int]],
    *,
    max_degree: int = 3,
    coefficient_bound: int = 10_000,
) -> PolynomialPrimitive:
    """Infer the unique integer polynomial up to max_degree fitting all rows.

    Requires max_degree+1 distinct inputs. The first max_degree+1 rows define
    the interpolation candidate; all remaining rows act as consistency checks.
    """
    max_degree = _integer(max_degree, "max_degree")
    coefficient_bound = _integer(coefficient_bound, "coefficient_bound")
    if max_degree < 0:
        raise ValueError("max_degree must be non-negative")
    if coefficient_bound < 0:
        raise ValueError("coefficient_bound must be non-negative")
    rows = _observations(examples)
    width = max_degree + 1
    if len(rows) < width:
        raise ValueError("need at least max_degree+1 distinct observations")
    basis = rows[:width]
    matrix = [
        [Fraction(x) ** power for power in range(width)]
        for x, _ in basis
    ]
    values = [Fraction(y) for _, y in basis]
    rational_coefficients = _solve_square(matrix, values)
    if any(item.denominator != 1 for item in rational_coefficients):
        raise ValueError("observations do not define integer polynomial coefficients")
    coefficients = [int(item) for item in rational_coefficients]
    while len(coefficients) > 1 and coefficients[-1] == 0:
        coefficients.pop()
    if any(abs(item) > coefficient_bound for item in coefficients):
        raise ValueError("polynomial coefficient exceeds configured bound")
    primitive = PolynomialPrimitive(tuple(coefficients))
    if not all(primitive(x) == y for x, y in rows):
        raise ValueError("no polynomial within the declared degree fits all observations")
    return primitive


def compose_polynomial_primitives(
    first: PolynomialPrimitive | PrimitivePipeline,
    second: PolynomialPrimitive | PrimitivePipeline,
) -> PrimitivePipeline:
    """Compose discovered primitives/pipelines without assuming cheap fusion."""
    if isinstance(first, PolynomialPrimitive):
        first_items = (first,)
    elif isinstance(first, PrimitivePipeline):
        first_items = first.primitives
    else:
        raise TypeError("first operand must be a polynomial primitive or pipeline")
    if isinstance(second, PolynomialPrimitive):
        second_items = (second,)
    elif isinstance(second, PrimitivePipeline):
        second_items = second.primitives
    else:
        raise TypeError("second operand must be a polynomial primitive or pipeline")
    return PrimitivePipeline(first_items + second_items)


def verify_polynomial_primitive(
    primitive: PolynomialPrimitive, examples: Sequence[tuple[int, int]]
) -> bool:
    if not isinstance(primitive, PolynomialPrimitive):
        raise TypeError("primitive must be a PolynomialPrimitive instance")
    rows = _observations(examples)
    return all(primitive(x) == y for x, y in rows)
