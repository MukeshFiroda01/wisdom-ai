"""Paired profile of legacy duplicate-global-fit and reused-global-fit paths.

Both paths receive identical training examples. The legacy path reproduces the
previous benchmark behavior: public contextual discovery followed by a second
global sparse-affine fit. The optimized path obtains the same global model
from the internal discovery call. Instrumentation wraps and delegates the
original support fitter; it does not change model selection.
"""
from __future__ import annotations

import argparse
import json
from time import perf_counter
from typing import Sequence

import numpy as np

from research.nra_event import noisy_sparse_affine_discovery as sparse
from research.nra_event.benchmark_contextual_robustness import _sample
from research.nra_event.contextual_sparse_affine import (
    _discover_contextual_sparse_affine_map_with_global_model,
    discover_contextual_sparse_affine_map_with_reason,
)


def _measure(call):
    original_fit = sparse._fit_support
    count = 0

    def counted_fit(x, y, features):
        nonlocal count
        count += 1
        return original_fit(x, y, features)

    sparse._fit_support = counted_fit
    started = perf_counter()
    try:
        result = call()
    finally:
        elapsed = perf_counter() - started
        sparse._fit_support = original_fit
    return result, count, elapsed


def profile_pair(examples: Sequence[tuple[Sequence[float], Sequence[float]]], *, optimized_first: bool = False) -> dict:
    def legacy():
        from research.nra_event.noisy_sparse_affine_discovery import discover_noisy_sparse_affine_map
        candidate, reason = discover_contextual_sparse_affine_map_with_reason(
            examples, max_features=2, minimum_improvement_bic=6.0
        )
        # The pre-optimization benchmark only performed the caller-side
        # global re-fit when contextual discovery proposed a candidate.
        global_model = (
            discover_noisy_sparse_affine_map(examples, max_features=2)
            if candidate is not None else None
        )
        return candidate, reason, global_model

    def optimized():
        return _discover_contextual_sparse_affine_map_with_global_model(
            examples, max_features=2, minimum_improvement_bic=6.0
        )

    calls = (("optimized", optimized), ("legacy", legacy)) if optimized_first else (("legacy", legacy), ("optimized", optimized))
    measured = {}
    for name, function in calls:
        result, fit_attempts, elapsed = _measure(function)
        measured[name] = {
            "result": result,
            "fit_attempts": fit_attempts,
            "elapsed_seconds": elapsed,
        }

    legacy_result = measured["legacy"]["result"]
    optimized_result = measured["optimized"]["result"]
    same_candidate = legacy_result[0] == optimized_result[0]
    same_reason = legacy_result[1] == optimized_result[1]
    # When discovery abstains, the old benchmark never performed the
    # caller-side re-fit; only compare global models on proposed candidates.
    same_global_model_for_candidate = (
        legacy_result[2] == optimized_result[2]
        if legacy_result[0] is not None else None
    )
    same_observable_result = (
        same_candidate and same_reason
        and (
            same_global_model_for_candidate is None
            or same_global_model_for_candidate
        )
    )
    if not same_observable_result:
        raise AssertionError("legacy and optimized paths returned different discovery results")

    legacy_fits = measured["legacy"]["fit_attempts"]
    optimized_fits = measured["optimized"]["fit_attempts"]
    return {
        "legacy_fit_attempts": legacy_fits,
        "optimized_fit_attempts": optimized_fits,
        "fit_attempts_saved": legacy_fits - optimized_fits,
        "legacy_elapsed_seconds": measured["legacy"]["elapsed_seconds"],
        "optimized_elapsed_seconds": measured["optimized"]["elapsed_seconds"],
        "same_candidate": same_candidate,
        "same_reason": same_reason,
        "same_global_model_for_candidate": same_global_model_for_candidate,
        "same_observable_result": same_observable_result,
        "discovery_reason": optimized_result[1],
        "candidate_found": optimized_result[0] is not None,
    }


def run(*, tasks_per_family: int = 1, seeds: tuple[int, ...] = (20261231, 20270101, 20270102, 20270103, 20270104), train_size: int = 500, noise: float = 0.04) -> dict:
    if tasks_per_family < 1 or not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("tasks_per_family and unique seeds must be positive")
    records = []
    task_index = 0
    for family in ("true_switch", "variance_only", "variance_distinct_correlated"):
        for seed in seeds:
            rng = np.random.default_rng(seed)
            for task in range(tasks_per_family):
                x, _, y = _sample(rng, family, train_size, noise)
                examples = [(row, (float(target),)) for row, target in zip(x, y)]
                record = profile_pair(examples, optimized_first=(task_index % 2 == 1))
                records.append({"family": family, "seed": seed, "task": task, **record})
                task_index += 1

    legacy = [r["legacy_fit_attempts"] for r in records]
    optimized = [r["optimized_fit_attempts"] for r in records]
    saved = [r["fit_attempts_saved"] for r in records]
    legacy_time = [r["legacy_elapsed_seconds"] for r in records]
    optimized_time = [r["optimized_elapsed_seconds"] for r in records]
    return {
        "protocol": {
            "tasks_per_family": tasks_per_family,
            "seeds": list(seeds),
            "train_size": train_size,
            "noise": noise,
            "families": ["true_switch", "variance_only", "variance_distinct_correlated"],
            "paired_examples": True,
            "alternating_execution_order": True,
            "legacy_path": "contextual discovery plus separate global sparse-affine fit, matching pre-optimization benchmark behavior",
            "optimized_path": "single internal discovery call returning the already-fitted global model",
            "instrumentation": "wraps and delegates the original _fit_support; no model-selection logic changed",
        },
        "tasks_profiled": len(records),
        "total_legacy_fit_attempts": sum(legacy),
        "total_optimized_fit_attempts": sum(optimized),
        "total_fit_attempts_saved": sum(saved),
        "mean_fit_attempts_saved_per_task": float(np.mean(saved)),
        "median_fit_attempts_saved_per_task": float(np.median(saved)),
        "total_legacy_elapsed_seconds": float(sum(legacy_time)),
        "total_optimized_elapsed_seconds": float(sum(optimized_time)),
        "mean_legacy_elapsed_seconds_per_task": float(np.mean(legacy_time)),
        "mean_optimized_elapsed_seconds_per_task": float(np.mean(optimized_time)),
        "all_candidate_results_identical": all(r["same_observable_result"] for r in records),
        "records": records,
        "limitations": [
            "Synthetic six-dimensional sparse-affine workloads only.",
            "Small paired profile is diagnostic, not a general performance claim.",
            "Wall time depends on runner hardware and NumPy/BLAS implementation.",
            "Fit attempts are not FLOPs or energy measurements.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks-per-family", type=int, default=1)
    parser.add_argument("--seeds", type=int, nargs="+", default=[20261231, 20270101, 20270102, 20270103, 20270104])
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--noise", type=float, default=0.04)
    args = parser.parse_args()
    print(json.dumps(run(tasks_per_family=args.tasks_per_family, seeds=tuple(args.seeds), train_size=args.train_size, noise=args.noise), indent=2))
