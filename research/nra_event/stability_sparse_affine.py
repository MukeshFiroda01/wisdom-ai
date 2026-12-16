"""Bootstrap stability diagnostics for noisy sparse affine discovery.

This is a conservative wrapper around the BIC learner: it does not create a
new estimator. It asks whether the selected support persists under row
resampling and abstains when the evidence is unstable.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np

from research.nra_event.noisy_sparse_affine_discovery import (
    NoisySparseAffineMap,
    discover_noisy_sparse_affine_map,
)


@dataclass(frozen=True)
class StabilityDiscovery:
    model: NoisySparseAffineMap | None
    support_frequencies: tuple[tuple[tuple[int, ...], float], ...]
    accepted: bool


def discover_stable_noisy_sparse_affine_map(
    examples: Sequence[tuple[Sequence[float], Sequence[float]]],
    *,
    max_features: int = 2,
    ambiguity_delta_bic: float = 2.0,
    bootstrap_replicates: int = 40,
    minimum_frequency: float = 0.8,
    minimum_valid_fraction: float = 0.7,
    seed: int = 0,
) -> StabilityDiscovery:
    """Return the full-data BIC model only if every output support is stable."""
    if (
        bootstrap_replicates < 1
        or not 0.5 < minimum_frequency <= 1.0
        or not 0.0 < minimum_valid_fraction <= 1.0
    ):
        return StabilityDiscovery(None, (), False)
    if len(examples) < 4:
        return StabilityDiscovery(None, (), False)

    full_model = discover_noisy_sparse_affine_map(
        examples,
        max_features=max_features,
        ambiguity_delta_bic=ambiguity_delta_bic,
    )
    if full_model is None:
        return StabilityDiscovery(None, (), False)

    rng = np.random.default_rng(seed)
    counts: list[dict[tuple[int, ...], int]] = [
        {} for _ in full_model.outputs
    ]
    valid = [0] * len(full_model.outputs)
    n = len(examples)
    for _ in range(bootstrap_replicates):
        indices = rng.integers(0, n, size=n)
        sample = [examples[int(index)] for index in indices]
        fitted = discover_noisy_sparse_affine_map(
            sample,
            max_features=max_features,
            ambiguity_delta_bic=ambiguity_delta_bic,
        )
        if fitted is None or len(fitted.outputs) != len(counts):
            continue
        for output_index, rule in enumerate(fitted.outputs):
            valid[output_index] += 1
            counts[output_index][rule.features] = (
                counts[output_index].get(rule.features, 0) + 1
            )

    frequencies = []
    stable = True
    for output_index, rule in enumerate(full_model.outputs):
        denominator = valid[output_index]
        frequency = (
            counts[output_index].get(rule.features, 0) / denominator
            if denominator else 0.0
        )
        frequencies.append((rule.features, frequency))
        enough_valid = denominator >= int(np.ceil(bootstrap_replicates * minimum_valid_fraction))
        stable = stable and enough_valid and frequency >= minimum_frequency

    return StabilityDiscovery(
        full_model if stable else None,
        tuple(frequencies),
        stable,
    )
