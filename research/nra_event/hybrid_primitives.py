"""Exact multivariable, one-threshold hybrid affine rule discovery.

The learner searches for one axis-aligned predicate and fits a separate
multivariable affine output rule on either side. It is deliberately narrow:
one scalar output, exact integer demonstrations, one threshold, no noise.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Sequence

VectorExample = tuple[Sequence[int], int]


@dataclass(frozen=True)
class AffineVectorRule:
    weights: tuple[Fraction, ...]
    intercept: Fraction

    def apply(self, values: Sequence[int | Fraction]) -> Fraction:
        if len(values) != len(self.weights):
            raise ValueError("input dimension does not match rule")
        return self.intercept + sum(
            (weight * value for weight, value in zip(self.weights, values)),
            Fraction(0),
        )


@dataclass(frozen=True)
class HybridAffinePrimitive:
    threshold_feature: int
    threshold: Fraction
    lower: AffineVectorRule
    upper: AffineVectorRule
    observations: int

    def apply(self, values: Sequence[int | Fraction]) -> Fraction:
        if self.threshold_feature >= len(values):
            raise ValueError("input dimension does not match primitive")
        rule = self.lower if Fraction(values[self.threshold_feature]) <= self.threshold else self.upper
        return rule.apply(values)


def _solve_unique(rows: list[tuple[tuple[int, ...], int]], dimensions: int) -> AffineVectorRule | None:
    """Solve exact overdetermined affine equations; reject rank deficiency."""
    width = dimensions + 1
    matrix = [
        [Fraction(1), *(Fraction(v) for v in x), Fraction(y)]
        for x, y in rows
    ]
    pivot_row = 0
    pivot_columns: list[int] = []
    for column in range(width):
        pivot = next((r for r in range(pivot_row, len(matrix)) if matrix[r][column]), None)
        if pivot is None:
            continue
        matrix[pivot_row], matrix[pivot] = matrix[pivot], matrix[pivot_row]
        scale = matrix[pivot_row][column]
        matrix[pivot_row] = [v / scale for v in matrix[pivot_row]]
        for r in range(len(matrix)):
            if r == pivot_row:
                continue
            factor = matrix[r][column]
            if factor:
                matrix[r] = [
                    a - factor * b
                    for a, b in zip(matrix[r], matrix[pivot_row])
                ]
        pivot_columns.append(column)
        pivot_row += 1
        if pivot_row == len(matrix):
            break

    for row in matrix:
        if not any(row[:width]) and row[width]:
            return None
    if len(pivot_columns) != width:
        return None
    solution = [Fraction(0)] * width
    for r, column in enumerate(pivot_columns):
        solution[column] = matrix[r][width]
    return AffineVectorRule(tuple(solution[1:]), solution[0])


def _fit(rows: list[tuple[tuple[int, ...], int]], dimensions: int) -> AffineVectorRule | None:
    rule = _solve_unique(rows, dimensions)
    if rule is None:
        return None
    if any(rule.apply(x) != y for x, y in rows):
        return None
    return rule


def discover_hybrid_affine_primitive(
    examples: Sequence[VectorExample],
) -> HybridAffinePrimitive | None:
    """Infer two exact affine regimes split by one feature threshold."""
    if not examples:
        return None
    normalized: list[tuple[tuple[int, ...], int]] = []
    dimensions = len(examples[0][0])
    if dimensions < 1:
        return None
    mapping: dict[tuple[int, ...], int] = {}
    for raw_x, raw_y in examples:
        x = tuple(raw_x)
        if len(x) != dimensions:
            return None
        if x in mapping and mapping[x] != raw_y:
            return None
        mapping[x] = raw_y
    normalized = list(mapping.items())
    if len(normalized) < 2 * (dimensions + 1):
        return None
    if _fit(normalized, dimensions) is not None:
        return None

    candidates = []
    for feature in range(dimensions):
        values = sorted({x[feature] for x, _ in normalized})
        for left_value, right_value in zip(values, values[1:]):
            threshold = Fraction(left_value + right_value, 2)
            lower_rows = [row for row in normalized if row[0][feature] <= threshold]
            upper_rows = [row for row in normalized if row[0][feature] > threshold]
            if len(lower_rows) < dimensions + 1 or len(upper_rows) < dimensions + 1:
                continue
            lower = _fit(lower_rows, dimensions)
            upper = _fit(upper_rows, dimensions)
            if lower is None or upper is None:
                continue
            balance = min(len(lower_rows), len(upper_rows))
            candidates.append((balance, -feature, -threshold, feature, threshold, lower, upper))

    if not candidates:
        return None
    _, _, _, feature, threshold, lower, upper = max(candidates, key=lambda item: item[:3])
    return HybridAffinePrimitive(feature, threshold, lower, upper, len(normalized))
