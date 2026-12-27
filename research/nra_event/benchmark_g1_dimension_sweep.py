"""G1 false-discovery sensitivity to null predictor dimensionality.

The response is null with respect to contextual switching. Increasing feature
count adds independent noise predictors while retaining the same 12 core
features. Selection is training-only and verification is on a fresh sample.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

import numpy as np

from research.nra_event.benchmark_contextual_alternative_nulls import _sample
from research.nra_event.benchmark_g1_correlation_sweep import _ratio_ci
from research.nra_event.contextual_mean_verification import verify_contextual_mean_change
from research.nra_event.contextual_sparse_affine import (
    _discover_contextual_sparse_affine_map_with_global_model,
)

DEFAULT_SEEDS = tuple(range(20261201, 20261231))
DEFAULT_FEATURE_COUNTS = (12, 24, 48, 96)


def run(
    seeds: Sequence[int] = DEFAULT_SEEDS,
    feature_counts: Sequence[int] = DEFAULT_FEATURE_COUNTS,
    tasks_per_seed: int = 10,
    train_size: int = 500,
    validation_size: int = 2000,
    noise: float = 0.04,
    alpha: float = 0.05,
) -> dict:
    if len(seeds) < 10 or len(set(seeds)) != len(seeds):
        raise ValueError("at least ten unique seeds required")
    if not feature_counts or len(set(feature_counts)) != len(feature_counts):
        raise ValueError("feature counts must be non-empty and unique")
    if any(type(p) is not int or p < 12 for p in feature_counts):
        raise ValueError("feature counts must be integers >= 12")
    if type(tasks_per_seed) is not int or tasks_per_seed < 1:
        raise ValueError("tasks_per_seed must be positive")
    if train_size < 60 or validation_size < 40 or noise <= 0 or not 0 < alpha < 1:
        raise ValueError("invalid sample sizes, noise, or alpha")

    results = []
    family = "high_dimensional_selection"
    for p_index, feature_count in enumerate(feature_counts):
        per_seed = []
        for seed in seeds:
            counts = {"requested": 0, "proposed": 0, "tested": 0, "unavailable": 0, "accepted": 0}
            selected_features: dict[str, int] = {}
            for task_index in range(tasks_per_seed):
                task_seed = seed * 1_000_003 + task_index
                # Separate deterministic streams keep train and validation
                # common-random-number paired across feature-count conditions.
                train_rng = np.random.default_rng(task_seed)
                validation_rng = np.random.default_rng(task_seed + 0x5EED5EED)
                xt, yt = _sample(
                    train_rng, family, train_size, noise, feature_count=feature_count
                )
                xv, yv = _sample(
                    validation_rng, family, validation_size, noise, feature_count=feature_count
                )
                examples = [(row, (float(target),)) for row, target in zip(xt, yt)]
                candidate, reason, global_model = _discover_contextual_sparse_affine_map_with_global_model(
                    examples, max_features=2, minimum_improvement_bic=6.0
                )
                counts["requested"] += 1
                if candidate is None or global_model is None:
                    continue
                counts["proposed"] += 1
                feature = int(candidate.context_feature)
                selected_features[str(feature)] = selected_features.get(str(feature), 0) + 1
                verified = verify_contextual_mean_change(
                    global_model, candidate, xv, yv,
                    alpha=alpha, minimum_region_samples=20,
                )
                p_value = verified.get("p_value")
                if p_value is None or not np.isfinite(float(p_value)):
                    counts["unavailable"] += 1
                else:
                    counts["tested"] += 1
                    counts["accepted"] += int(float(p_value) < alpha)
            per_seed.append({"seed": int(seed), **counts})
        requested = [row["requested"] for row in per_seed]
        tested = [row["tested"] for row in per_seed]
        accepted = [row["accepted"] for row in per_seed]
        proposed = [row["proposed"] for row in per_seed]
        results.append({
            "feature_count": feature_count,
            "tasks_requested": int(sum(requested)),
            "candidate_proposals": int(sum(proposed)),
            "verifier_tests": int(sum(tested)),
            "verifier_unavailable": int(sum(row["unavailable"] for row in per_seed)),
            "false_accepts": int(sum(accepted)),
            "proposal_rate": _ratio_ci(proposed, requested, 20269300 + p_index),
            "false_accept_rate_all_null_tasks": _ratio_ci(accepted, requested, 20269400 + p_index),
            "false_accept_rate_verifier_tested": _ratio_ci(accepted, tested, 20269500 + p_index),
            "selected_context_feature_counts": selected_features,
            "per_seed": per_seed,
        })
    return {
        "protocol": {
            "purpose": "measure G1 false-discovery inflation as independent null predictors increase",
            "seeds": list(seeds),
            "seed_count": len(seeds),
            "tasks_per_seed_per_dimension": tasks_per_seed,
            "feature_counts_predeclared": list(feature_counts),
            "null_family": family,
            "train_size": train_size,
            "validation_size": validation_size,
            "candidate_max_features": 2,
            "minimum_improvement_bic": 6.0,
            "alpha": alpha,
            "training_only_candidate_selection": True,
            "independent_validation_verification": True,
            "paired_design": "common random numbers: the 12 core predictors and response-noise draws are identical across dimensions for each seed/task; only independent nuisance predictors are added",
            "bootstrap_unit": "seed cluster",
            "frozen_track1_threshold_changed": False,
            "total_null_tasks": len(seeds) * tasks_per_seed * len(feature_counts),
        },
        "results": results,
        "scope_warning": "Synthetic null-family dimensionality stress only; it does not replace the frozen G1 seven-family acceptance matrix.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=list(DEFAULT_SEEDS))
    parser.add_argument("--feature-counts", nargs="+", type=int, default=list(DEFAULT_FEATURE_COUNTS))
    parser.add_argument("--tasks-per-seed", type=int, default=10)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = run(args.seeds, args.feature_counts, args.tasks_per_seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(payload["results"], indent=2))
