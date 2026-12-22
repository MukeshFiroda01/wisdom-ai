"""Noise-aware sparse affine identification using exhaustive subset selection.

This is a conventional statistical baseline (least squares + BIC), included to
test whether compact mechanisms remain identifiable under measurement noise.
It deliberately abstains when distinct supports have near-equivalent evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from math import isfinite, log
from typing import Sequence

import numpy as np


@dataclass(frozen=True)
class NoisySparseOutputRule:
    features: tuple[int, ...]
    coefficients: tuple[float, ...]
    residual_rms: float
    bic: float

    def apply(self, values: Sequence[float]) -> float:
        return self.coefficients[0] + sum(
            weight * float(values[index])
            for index, weight in zip(self.features, self.coefficients[1:])
        )


@dataclass(frozen=True)
class NoisySparseAffineMap:
    input_dimensions: int
    outputs: tuple[NoisySparseOutputRule, ...]

    def apply(self, values: Sequence[float]) -> tuple[float, ...]:
        if len(values) != self.input_dimensions:
            raise ValueError("input dimension does not match map")
        return tuple(rule.apply(values) for rule in self.outputs)

    @property
    def parameter_count(self) -> int:
        return sum(len(rule.coefficients) for rule in self.outputs)

    @property
    def multiply_add_count(self) -> int:
        return sum(len(rule.features) for rule in self.outputs)


def _fit_support(
    x: np.ndarray, y: np.ndarray, features: tuple[int, ...]
) -> NoisySparseOutputRule | None:
    design = np.column_stack((np.ones(x.shape[0]), x[:, features]))
    if x.shape[0] <= design.shape[1]:
        return None
    try:
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            coefficients, _, rank, _ = np.linalg.lstsq(design, y, rcond=None)
            if rank != design.shape[1] or not np.isfinite(coefficients).all():
                return None
            residual = y - design @ coefficients
            if not np.isfinite(residual).all():
                return None
            rss_value = float(residual @ residual)
            if not isfinite(rss_value):
                return None
            rss = max(rss_value, np.finfo(float).tiny)
            n, k = x.shape[0], design.shape[1]
            residual_rms = float(np.sqrt(rss / n))
            bic = n * log(rss / n) + k * log(n)
    except (np.linalg.LinAlgError, ValueError, OverflowError, FloatingPointError):
        return None
    if not isfinite(residual_rms) or not isfinite(bic):
        return None
    return NoisySparseOutputRule(
        features=features,
        coefficients=tuple(float(value) for value in coefficients),
        residual_rms=residual_rms,
        bic=bic,
    )


def discover_noisy_sparse_affine_map(
    examples: Sequence[tuple[Sequence[float], Sequence[float]]],
    *,
    max_features: int = 2,
    ambiguity_delta_bic: float = 2.0,
    allow_ambiguous: bool = False,
) -> NoisySparseAffineMap | None:
    """Fit sparse affine outputs; return None when best supports are ambiguous.

    BIC compares support sizes and fit quality. By default, a different
    support within ambiguity_delta_bic of the best BIC causes abstention.
    allow_ambiguous=True is reserved for diagnostic baselines that need the
    minimum BIC score even when the corresponding support is not identified.
    """
    try:
        threshold_valid = (
            not isinstance(ambiguity_delta_bic, bool)
            and isfinite(ambiguity_delta_bic)
            and ambiguity_delta_bic >= 0
        )
    except (TypeError, ValueError, OverflowError):
        threshold_valid = False
    if (
        not examples
        or not threshold_valid
        or isinstance(max_features, bool)
        or not isinstance(max_features, int)
        or max_features < 0
        or not isinstance(allow_ambiguous, bool)
    ):
        return None

    try:
        dimensions = len(examples[0][0])
        output_dimensions = len(examples[0][1])
        if dimensions < 1 or output_dimensions < 1 or max_features > dimensions:
            return None
        x = np.asarray([row[0] for row in examples], dtype=float)
        y = np.asarray([row[1] for row in examples], dtype=float)
    except (TypeError, ValueError, IndexError, KeyError):
        return None
    if x.ndim != 2 or y.ndim != 2 or x.shape[1] != dimensions:
        return None
    if y.shape != (x.shape[0], output_dimensions):
        return None
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        return None

    rules = []
    for output_index in range(output_dimensions):
        candidates = []
        for size in range(max_features + 1):
            for features in combinations(range(dimensions), size):
                fitted = _fit_support(x, y[:, output_index], features)
                if fitted is not None:
                    candidates.append(fitted)
        if not candidates:
            return None
        candidates.sort(key=lambda rule: (rule.bic, len(rule.features), rule.features))
        best = candidates[0]
        near_ties = [
            candidate for candidate in candidates[1:]
            if candidate.features != best.features
            and candidate.bic - best.bic <= ambiguity_delta_bic
        ]
        if near_ties and not allow_ambiguous:
            return None
        rules.append(best)

    return NoisySparseAffineMap(dimensions, tuple(rules))
