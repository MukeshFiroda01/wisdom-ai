"""Discover a context-gated pair of noisy sparse affine mechanisms.

A single observed context coordinate selects one of two locally sparse affine
maps. This is a bounded hybrid-systems identification baseline, not a general
conditional-computation architecture.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import log
from typing import Sequence

from research.nra_event.noisy_sparse_affine_discovery import (
    NoisySparseAffineMap,
    discover_noisy_sparse_affine_map,
)


@dataclass(frozen=True)
class ContextualSparseAffineMap:
    input_dimensions: int
    context_feature: int
    threshold: float
    lower: NoisySparseAffineMap
    upper: NoisySparseAffineMap
    bic: float

    def apply(self, values: Sequence[float]) -> tuple[float, ...]:
        if len(values) != self.input_dimensions:
            raise ValueError("input dimension does not match map")
        selected = self.lower if float(values[self.context_feature]) <= self.threshold else self.upper
        return selected.apply(values)

    @property
    def parameter_count(self) -> int:
        return self.lower.parameter_count + self.upper.parameter_count + 2


def _map_bic(model: NoisySparseAffineMap) -> float:
    return sum(rule.bic for rule in model.outputs)


def discover_contextual_sparse_affine_map(
    examples: Sequence[tuple[Sequence[float], Sequence[float]]],
    *,
    max_features: int = 2,
    min_region_samples: int | None = None,
    ambiguity_delta_bic: float = 2.0,
    minimum_improvement_bic: float = 6.0,
) -> ContextualSparseAffineMap | None:
    """Discover one context threshold and two sparse affine regimes.

    The context feature is allowed to participate in either local model. A
    candidate must improve over a single global sparse-affine model by the
    configured BIC margin. Near-equivalent distinct partitions cause abstention.
    """
    if not examples or minimum_improvement_bic < 0 or ambiguity_delta_bic < 0:
        return None
    try:
        dimensions = len(examples[0][0])
        outputs = len(examples[0][1])
        x_rows = [tuple(float(v) for v in x) for x, _ in examples]
        y_rows = [tuple(float(v) for v in y) for _, y in examples]
    except (TypeError, ValueError):
        return None
    if dimensions < 1 or outputs < 1 or any(len(x) != dimensions for x in x_rows):
        return None
    if any(len(y) != outputs for y in y_rows):
        return None

    normalized = list(zip(x_rows, y_rows))
    global_model = discover_noisy_sparse_affine_map(
        normalized, max_features=max_features,
        ambiguity_delta_bic=ambiguity_delta_bic,
    )
    if global_model is None:
        return None
    global_bic = _map_bic(global_model)

    minimum = min_region_samples or max(12, 4 * (max_features + 1))
    if minimum < 2 * (max_features + 1):
        return None

    candidates = []
    for feature in range(dimensions):
        values = sorted({row[feature] for row in x_rows})
        for left_value, right_value in zip(values, values[1:]):
            threshold = (left_value + right_value) / 2.0
            lower_rows = [pair for pair in normalized if pair[0][feature] <= threshold]
            upper_rows = [pair for pair in normalized if pair[0][feature] > threshold]
            if len(lower_rows) < minimum or len(upper_rows) < minimum:
                continue
            lower = discover_noisy_sparse_affine_map(
                lower_rows, max_features=max_features,
                ambiguity_delta_bic=ambiguity_delta_bic,
            )
            if lower is None:
                continue
            upper = discover_noisy_sparse_affine_map(
                upper_rows, max_features=max_features,
                ambiguity_delta_bic=ambiguity_delta_bic,
            )
            if upper is None:
                continue
            # Separate local fits plus one additional threshold parameter.
            score = _map_bic(lower) + _map_bic(upper) + log(len(examples))
            if global_bic - score < minimum_improvement_bic:
                continue
            candidates.append((score, feature, threshold, lower, upper))

    if not candidates:
        return None
    candidates.sort(key=lambda item: (item[0], item[1], item[2]))
    best = candidates[0]
    near = [
        candidate for candidate in candidates[1:]
        if candidate[0] - best[0] <= ambiguity_delta_bic
        and (candidate[1], candidate[2]) != (best[1], best[2])
    ]
    if near:
        return None
    return ContextualSparseAffineMap(
        dimensions, best[1], best[2], best[3], best[4], best[0]
    )
