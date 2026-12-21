"""Profile actual least-squares support-fit attempts in contextual discovery.

This is instrumentation only: it wraps the existing _fit_support function,
records calls and elapsed wall time, and delegates every call unchanged.
It does not modify candidate scoring, thresholds, or model selection.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from time import perf_counter
from typing import Sequence

import numpy as np

from research.nra_event import noisy_sparse_affine_discovery as sparse
from research.nra_event.benchmark_contextual_robustness import _sample
from research.nra_event.contextual_sparse_affine import (
    discover_contextual_sparse_affine_map_with_reason,
)


def profile_task(
    examples: Sequence[tuple[Sequence[float], Sequence[float]]],
    *,
    max_features: int = 2,
    minimum_improvement_bic: float = 6.0,
) -> dict:
    """Run one unchanged discovery and count actual support-fit calls."""
    original_fit = sparse._fit_support
    calls = 0
    by_rows: Counter[int] = Counter()
    by_support_size: Counter[int] = Counter()

    def counted_fit(x: np.ndarray, y: np.ndarray, features: tuple[int, ...]):
        nonlocal calls
        calls += 1
        by_rows[int(x.shape[0])] += 1
        by_support_size[len(features)] += 1
        return original_fit(x, y, features)

    sparse._fit_support = counted_fit
    start = perf_counter()
    try:
        candidate, reason = discover_contextual_sparse_affine_map_with_reason(
            examples,
            max_features=max_features,
            minimum_improvement_bic=minimum_improvement_bic,
        )
    finally:
        elapsed = perf_counter() - start
        sparse._fit_support = original_fit

    return {
        "fit_attempts": calls,
        "elapsed_seconds": elapsed,
        "discovery_reason": reason,
        "candidate_found": candidate is not None,
        "fit_attempts_by_support_size": {
            str(k): by_support_size[k] for k in sorted(by_support_size)
        },
        "fit_attempts_by_training_rows": {
            str(k): by_rows[k] for k in sorted(by_rows)
        },
    }


def run(
    *,
    tasks_per_family: int = 1,
    seeds: tuple[int, ...] = (20261231,),
    train_size: int = 500,
    noise: float = 0.04,
) -> dict:
    if (
        not isinstance(tasks_per_family, int)
        or isinstance(tasks_per_family, bool)
        or tasks_per_family < 1
        or not seeds
        or any(not isinstance(seed, int) or isinstance(seed, bool) for seed in seeds)
        or len(set(seeds)) != len(seeds)
    ):
        raise ValueError("tasks_per_family and unique integer seeds must be positive")
    if (
        not isinstance(train_size, int)
        or isinstance(train_size, bool)
        or train_size < 60
        or isinstance(noise, (bool, np.bool_))
        or not isinstance(noise, (int, float, np.integer, np.floating))
        or not math.isfinite(float(noise))
        or float(noise) <= 0
    ):
        raise ValueError("train_size must be an integer >=60 and noise must be finite and positive")

    records = []
    for family in ("true_switch", "variance_only", "variance_distinct_correlated"):
        for seed in seeds:
            rng = np.random.default_rng(seed)
            for task in range(tasks_per_family):
                x, _, y = _sample(rng, family, train_size, noise)
                examples = [(row, (float(target),)) for row, target in zip(x, y)]
                measured = profile_task(examples)
                records.append({
                    "family": family,
                    "seed": seed,
                    "task": task,
                    "train_size": train_size,
                    **measured,
                })

    counts = [record["fit_attempts"] for record in records]
    times = [record["elapsed_seconds"] for record in records]
    return {
        "protocol": {
            "tasks_per_family": tasks_per_family,
            "seeds": list(seeds),
            "train_size": train_size,
            "noise": noise,
            "families": ["true_switch", "variance_only", "variance_distinct_correlated"],
            "instrumentation": "wraps and delegates the original _fit_support; no model-selection logic is changed",
        },
        "tasks_profiled": len(records),
        "total_fit_attempts": sum(counts),
        "mean_fit_attempts_per_task": float(np.mean(counts)) if counts else None,
        "min_fit_attempts_per_task": min(counts) if counts else None,
        "max_fit_attempts_per_task": max(counts) if counts else None,
        "total_elapsed_seconds": float(sum(times)),
        "mean_elapsed_seconds_per_task": float(np.mean(times)) if times else None,
        "records": records,
        "limitations": [
            "Observed only for the stated seeds, task count, and synthetic families.",
            "Wall time depends on runner hardware and NumPy/BLAS implementation.",
            "Counts support-fit attempts, not floating-point operations.",
            "This profiles contextual discovery; any separate caller-side global-model recheck must be profiled separately.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks-per-family", type=int, default=1)
    parser.add_argument("--seeds", type=int, nargs="+", default=[20261231])
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--noise", type=float, default=0.04)
    args = parser.parse_args()
    print(json.dumps(run(
        tasks_per_family=args.tasks_per_family,
        seeds=tuple(args.seeds),
        train_size=args.train_size,
        noise=args.noise,
    ), indent=2))
