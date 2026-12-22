"""Measure the real G1 alternative-null discovery workload on one exact task.

This is instrumentation only: it delegates every support fit to the existing
least-squares implementation and leaves search, scoring and abstention intact.
"""
from __future__ import annotations

import argparse
import json
import platform
from collections import Counter

import numpy as np

from research.nra_event import noisy_sparse_affine_discovery as sparse
from research.nra_event.benchmark_contextual_alternative_nulls import _sample
from research.nra_event.contextual_sparse_affine import (
    _discover_contextual_sparse_affine_map_with_global_model,
)


def profile_task(
    family: str = "true_switch",
    seed: int = 20261231,
    train_size: int = 500,
    noise: float = 0.04,
) -> dict:
    if family not in ("true_switch", "homoskedastic_correlated",
                      "heteroskedastic_independent", "heteroskedastic_correlated",
                      "smooth_nonlinear", "heavy_tail_contamination",
                      "high_dimensional_selection"):
        raise ValueError("unknown alternative-null family")
    if train_size < 60 or not np.isfinite(noise) or noise <= 0:
        raise ValueError("train_size must be >=60 and noise must be finite and positive")

    rng = np.random.default_rng(seed)
    x, y = _sample(rng, family, train_size, noise)
    examples = [(row, (float(target),)) for row, target in zip(x, y)]

    original_fit = sparse._fit_support
    attempts = 0
    by_support_size: Counter[int] = Counter()
    by_region_rows: Counter[int] = Counter()

    def counted_fit(matrix, target, features):
        nonlocal attempts
        attempts += 1
        by_support_size[len(features)] += 1
        by_region_rows[int(matrix.shape[0])] += 1
        return original_fit(matrix, target, features)

    sparse._fit_support = counted_fit
    from time import perf_counter
    started = perf_counter()
    try:
        candidate, reason, global_model = _discover_contextual_sparse_affine_map_with_global_model(
            examples, max_features=2, minimum_improvement_bic=6.0
        )
    finally:
        elapsed = perf_counter() - started
        sparse._fit_support = original_fit

    return {
        "protocol": {
            "family": family, "seed": seed, "train_size": train_size,
            "input_dimensions": int(x.shape[1]), "max_features": 2,
            "minimum_improvement_bic": 6.0,
            "instrumentation": "wraps and delegates existing _fit_support",
            "selection_and_scoring_changed": False,
        },
        "measurement": {
            "support_fit_attempts": attempts,
            "fit_attempts_by_support_size": {
                str(k): by_support_size[k] for k in sorted(by_support_size)
            },
            "distinct_region_row_counts": len(by_region_rows),
            "most_common_region_row_counts": [
                {"rows": n, "fit_attempts": count}
                for n, count in by_region_rows.most_common(10)
            ],
            "elapsed_seconds": elapsed,
            "candidate_found": candidate is not None,
            "discovery_reason": reason,
            "global_model_found": global_model is not None,
            "python": platform.python_version(),
            "numpy": np.__version__,
        },
        "limitations": [
            "One synthetic task is a workload profile, not a performance generalization.",
            "Fit attempts are not FLOPs, CPU time, peak memory, energy or cost.",
            "Wall time depends on runner hardware and BLAS implementation.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--family", default="true_switch")
    parser.add_argument("--seed", type=int, default=20261231)
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--noise", type=float, default=0.04)
    args = parser.parse_args()
    print(json.dumps(profile_task(args.family, args.seed, args.train_size, args.noise), indent=2))
