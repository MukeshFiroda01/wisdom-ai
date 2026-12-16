"""Exact sparse affine map discovery from raw vector input/output examples.

Each output coordinate is inferred independently as an affine function of a
small subset of input coordinates. The feature vocabulary is not supplied;
only a maximum support size is configured. This is a classical sparse
system-identification baseline, not a claim of a new learning theory.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from typing import Sequence

Vector = tuple[int, ...]


def _unique_solution(
    rows: Sequence[tuple[tuple[int, ...], int]],
    features: tuple[int, ...],
    dimensions: int,
) -> tuple[Fraction, ...] | None:
    # Unknowns are intercept followed by coefficients for selected features.
    width = len(features) + 1
    matrix = [
        [Fraction(1), *(Fraction(x[i]) for i in features), Fraction(y)]
        for x, y in rows
    ]
    pivot_row = 0
    pivots: list[int] = []
    for column in range(width):
        pivot = next(
            (r for r in range(pivot_row, len(matrix)) if matrix[r][column]),
            None,
        )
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
        pivots.append(column)
        pivot_row += 1
        if pivot_row == len(matrix):
            break

    for row in matrix:
        if not any(row[:width]) and row[width]:
            return None
    if len(pivots) != width:
        return None
    solution = [Fraction(0)] * width
    for row_index, column in enumerate(pivots):
        solution[column] = matrix[row_index][width]
    return tuple(solution)


@dataclass(frozen=True)
class SparseOutputRule:
    features: tuple[int, ...]
    coefficients: tuple[Fraction, ...]  # intercept, then selected weights

    def apply(self, values: Sequence[int]) -> Fraction:
        return self.coefficients[0] + sum(
            (weight * values[index]
             for index, weight in zip(self.features, self.coefficients[1:])),
            Fraction(0),
        )


@dataclass(frozen=True)
class SparseAffineMap:
    input_dimensions: int
    outputs: tuple[SparseOutputRule, ...]
    candidate_subsets_examined: int

    def apply(self, values: Sequence[int]) -> tuple[Fraction, ...]:
        if len(values) != self.input_dimensions:
            raise ValueError("input dimension does not match map")
        return tuple(rule.apply(values) for rule in self.outputs)

    @property
    def parameter_count(self) -> int:
        return sum(len(rule.coefficients) for rule in self.outputs)

    @property
    def multiply_add_count(self) -> int:
        return sum(len(rule.features) for rule in self.outputs)


def discover_sparse_affine_map(
    examples: Sequence[tuple[Sequence[int], Sequence[int]]],
    *,
    max_features: int = 2,
) -> SparseAffineMap | None:
    """Infer the minimum-support exact affine map consistent with examples.

    A result is returned only when every output has exactly one identifiable
    minimum-support rule. If distinct supports explain the demonstrations
    equally well, the learner abstains instead of choosing by feature order.
    """
    if not examples or max_features < 0:
        return None
    dimensions = len(examples[0][0])
    output_dimensions = len(examples[0][1])
    if dimensions < 1 or output_dimensions < 1 or max_features > dimensions:
        return None

    normalized = []
    for raw_x, raw_y in examples:
        x, y = tuple(raw_x), tuple(raw_y)
        if len(x) != dimensions or len(y) != output_dimensions:
            return None
        normalized.append((x, y))

    rules = []
    examined = 0
    for output_index in range(output_dimensions):
        rows = [(x, y[output_index]) for x, y in normalized]
        found: list[SparseOutputRule] = []
        for support_size in range(max_features + 1):
            candidates: list[SparseOutputRule] = []
            for features in combinations(range(dimensions), support_size):
                examined += 1
                coefficients = _unique_solution(rows, features, dimensions)
                if coefficients is None:
                    continue
                rule = SparseOutputRule(features, coefficients)
                if all(rule.apply(x) == y for x, y in rows):
                    candidates.append(rule)
            if candidates:
                found = candidates
                break
        if len(found) != 1:
            return None
        rules.append(found[0])

    return SparseAffineMap(dimensions, tuple(rules), examined)
