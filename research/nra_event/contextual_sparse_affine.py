"""Discover a context-gated pair of noisy sparse affine mechanisms.

A single observed context coordinate selects one of two locally sparse affine
maps. This is a bounded hybrid-systems identification baseline, not a general
conditional-computation architecture.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, log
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


def _split_threshold(left_value: float, right_value: float) -> float:
    """Return a finite threshold separating adjacent finite float values.

    Halving before addition avoids overflow for large same-sign values. If no
    representable float lies strictly between the inputs, use the lower value;
    the resulting <= / > partition still separates the two observed values.
    """
    threshold = left_value / 2.0 + right_value / 2.0
    if threshold < left_value or threshold >= right_value:
        return left_value
    return threshold


def _discover_contextual_sparse_affine_map_with_global_model(
    examples: Sequence[tuple[Sequence[float], Sequence[float]]],
    *,
    max_features: int = 2,
    min_region_samples: int | None = None,
    ambiguity_delta_bic: float = 2.0,
    minimum_improvement_bic: float = 6.0,
    allow_ambiguous_global_baseline: bool = False,
    separate_region_variance_penalty: bool = False,
) -> tuple[ContextualSparseAffineMap | None, str, NoisySparseAffineMap | None]:
    """Discover a contextual map and return its diagnostic outcome and global fit.

    Diagnostic labels describe the first terminal stage of this discovery run;
    they do not alter the search, scoring, or abstention thresholds.
    """
    try:
        thresholds_valid = (
            not isinstance(minimum_improvement_bic, bool)
            and not isinstance(ambiguity_delta_bic, bool)
            and isfinite(minimum_improvement_bic)
            and isfinite(ambiguity_delta_bic)
            and minimum_improvement_bic >= 0
            and ambiguity_delta_bic >= 0
        )
    except (TypeError, ValueError, OverflowError):
        thresholds_valid = False
    if (
        not examples
        or not thresholds_valid
        or isinstance(max_features, bool)
        or not isinstance(max_features, int)
        or max_features < 0
        or not isinstance(allow_ambiguous_global_baseline, bool)
        or not isinstance(separate_region_variance_penalty, bool)
        or (
            min_region_samples is not None
            and (
                isinstance(min_region_samples, bool)
                or not isinstance(min_region_samples, int)
                or min_region_samples < 1
            )
        )
    ):
        return None, "invalid_input", None
    try:
        dimensions = len(examples[0][0])
        outputs = len(examples[0][1])
        x_rows = [tuple(float(v) for v in x) for x, _ in examples]
        y_rows = [tuple(float(v) for v in y) for _, y in examples]
    except (TypeError, ValueError, OverflowError, IndexError, KeyError):
        return None, "invalid_input", None
    if (
        dimensions < 1
        or outputs < 1
        or max_features > dimensions
        or any(len(x) != dimensions for x in x_rows)
    ):
        return None, "invalid_input", None
    if any(len(y) != outputs for y in y_rows):
        return None, "invalid_input", None

    normalized = list(zip(x_rows, y_rows))
    global_model = discover_noisy_sparse_affine_map(
        normalized, max_features=max_features,
        ambiguity_delta_bic=ambiguity_delta_bic,
        allow_ambiguous=allow_ambiguous_global_baseline,
    )
    if global_model is None:
        return None, "global_fit_failed", None
    global_bic = _map_bic(global_model)

    minimum = (
        max(12, 4 * (max_features + 1))
        if min_region_samples is None else min_region_samples
    )
    if minimum < 2 * (max_features + 1):
        return None, "invalid_min_region_samples", global_model

    candidates = []
    eligible_partitions = 0
    lower_fit_successes = 0
    upper_fit_successes = 0
    scored_partitions = 0
    improvement_partitions = 0
    for feature in range(dimensions):
        values = sorted({row[feature] for row in x_rows})
        for left_value, right_value in zip(values, values[1:]):
            threshold = _split_threshold(left_value, right_value)
            lower_rows = [pair for pair in normalized if pair[0][feature] <= threshold]
            upper_rows = [pair for pair in normalized if pair[0][feature] > threshold]
            if len(lower_rows) < minimum or len(upper_rows) < minimum:
                continue
            eligible_partitions += 1
            lower = discover_noisy_sparse_affine_map(
                lower_rows, max_features=max_features,
                ambiguity_delta_bic=ambiguity_delta_bic,
            )
            if lower is None:
                continue
            lower_fit_successes += 1
            upper = discover_noisy_sparse_affine_map(
                upper_rows, max_features=max_features,
                ambiguity_delta_bic=ambiguity_delta_bic,
            )
            if upper is None:
                continue
            upper_fit_successes += 1
            # The baseline score includes the extra threshold parameter.
            # The optional correction adds the incremental BIC cost of one
            # additional residual-variance parameter per output when the two
            # regimes estimate separate residual scales. It is off by default
            # to preserve the original scoring rule during sensitivity tests.
            variance_penalty = (
                outputs * (
                    log(len(lower_rows)) + log(len(upper_rows)) - log(len(examples))
                )
                if separate_region_variance_penalty else 0.0
            )
            score = (
                _map_bic(lower) + _map_bic(upper)
                + log(len(examples)) + variance_penalty
            )
            scored_partitions += 1
            if global_bic - score < minimum_improvement_bic:
                continue
            improvement_partitions += 1
            candidates.append((score, feature, threshold, lower, upper))

    if not candidates:
        if eligible_partitions == 0:
            return None, "no_eligible_partition", global_model
        if lower_fit_successes == 0:
            return None, "lower_fit_failed", global_model
        if upper_fit_successes == 0:
            return None, "upper_fit_failed", global_model
        if scored_partitions and improvement_partitions == 0:
            return None, "insufficient_bic_improvement", global_model
        return None, "no_candidate_after_scoring", global_model

    candidates.sort(key=lambda item: (item[0], item[1], item[2]))
    best = candidates[0]
    near = [
        candidate for candidate in candidates[1:]
        if candidate[0] - best[0] <= ambiguity_delta_bic
        and (candidate[1], candidate[2]) != (best[1], best[2])
    ]
    if near:
        return None, "ambiguous_threshold", global_model
    return ContextualSparseAffineMap(
        dimensions, best[1], best[2], best[3], best[4], best[0]
    ), "accepted", global_model


def discover_contextual_sparse_affine_map_with_reason(
    examples: Sequence[tuple[Sequence[float], Sequence[float]]],
    *,
    max_features: int = 2,
    min_region_samples: int | None = None,
    ambiguity_delta_bic: float = 2.0,
    minimum_improvement_bic: float = 6.0,
) -> tuple[ContextualSparseAffineMap | None, str]:
    """Discover a contextual map and return an exclusive diagnostic outcome."""
    candidate, reason, _global_model = _discover_contextual_sparse_affine_map_with_global_model(
        examples,
        max_features=max_features,
        min_region_samples=min_region_samples,
        ambiguity_delta_bic=ambiguity_delta_bic,
        minimum_improvement_bic=minimum_improvement_bic,
    )
    return candidate, reason


def discover_contextual_sparse_affine_map(
    examples: Sequence[tuple[Sequence[float], Sequence[float]]],
    *,
    max_features: int = 2,
    min_region_samples: int | None = None,
    ambiguity_delta_bic: float = 2.0,
    minimum_improvement_bic: float = 6.0,
) -> ContextualSparseAffineMap | None:
    """Discover a context-gated map, preserving the original return contract."""
    model, _reason = discover_contextual_sparse_affine_map_with_reason(
        examples,
        max_features=max_features,
        min_region_samples=min_region_samples,
        ambiguity_delta_bic=ambiguity_delta_bic,
        minimum_improvement_bic=minimum_improvement_bic,
    )
    return model
