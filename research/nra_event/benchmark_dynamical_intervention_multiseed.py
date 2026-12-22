"""Multi-seed audit for the dynamical intervention-transfer domain."""
from __future__ import annotations

import argparse
import json

import numpy as np

from research.nra_event.dynamical_intervention import run_transfer


def _bootstrap_mean_interval(values: list[float], seed: int, replicates: int) -> list[float]:
    data = np.asarray(values, dtype=np.float64)
    if data.ndim != 1 or data.size < 2 or not np.all(np.isfinite(data)):
        raise ValueError("at least two finite seed-level values are required")
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, data.size, size=(replicates, data.size))
    means = data[indices].mean(axis=1)
    low, high = np.quantile(means, [0.025, 0.975])
    return [float(low), float(high)]


def run_multiseed(
    seeds: list[int],
    *,
    observational_samples: int = 2000,
    intervention_sizes: list[int] | None = None,
    test_samples: int = 2000,
    bootstrap_replicates: int = 10000,
) -> dict:
    sizes = intervention_sizes if intervention_sizes is not None else [250, 1000, 4000]
    if len(seeds) < 5 or len(set(seeds)) != len(seeds):
        raise ValueError("at least five distinct seeds are required")
    if observational_samples < 10 or test_samples < 10 or not sizes:
        raise ValueError("sample counts and intervention sizes must be positive")
    if any(isinstance(n, bool) or not isinstance(n, int) or n < 10 for n in sizes):
        raise ValueError("intervention sizes must be integers >= 10")
    if bootstrap_replicates < 1000:
        raise ValueError("at least 1000 bootstrap replicates are required")

    rows = []
    summaries = []
    for intervention_n in sizes:
        reductions = []
        matched_reductions = []
        baseline_errors = []
        matched_baseline_errors = []
        supported_errors = []
        coefficient_errors = []
        for seed in seeds:
            result = run_transfer(
                seed=seed,
                observational_samples=observational_samples,
                intervention_samples=intervention_n,
                test_samples=test_samples,
            )
            reductions.append(float(result["relative_rmse_reduction"]))
            matched_reductions.append(float(result["matched_relative_rmse_reduction"]))
            baseline_errors.append(float(result["baseline_interventional_rmse"]))
            matched_baseline_errors.append(float(result["matched_baseline_interventional_rmse"]))
            supported_errors.append(float(result["intervention_supported_rmse"]))
            coefficients = np.asarray(result["intervention_supported_coefficients"])
            coefficient_errors.append(float(np.linalg.norm(coefficients - np.array([0.7, 1.4]))))
            rows.append({
                "seed": seed,
                "intervention_samples": intervention_n,
                "baseline_interventional_rmse": result["baseline_interventional_rmse"],
                "matched_baseline_interventional_rmse": result["matched_baseline_interventional_rmse"],
                "intervention_supported_rmse": result["intervention_supported_rmse"],
                "relative_rmse_reduction_unequal_training_sizes": result["relative_rmse_reduction"],
                "matched_relative_rmse_reduction": result["matched_relative_rmse_reduction"],
                "intervention_supported_coefficients": result["intervention_supported_coefficients"],
                "coefficient_error_l2": coefficient_errors[-1],
            })
        summaries.append({
            "intervention_samples": intervention_n,
            "seed_count": len(seeds),
            "mean_relative_rmse_reduction_unequal_training_sizes": float(np.mean(reductions)),
            "unequal_training_sizes_seed_bootstrap_95_ci": _bootstrap_mean_interval(
                reductions, 700_000 + intervention_n, bootstrap_replicates
            ),
            "mean_matched_relative_rmse_reduction": float(np.mean(matched_reductions)),
            "matched_relative_rmse_reduction_seed_bootstrap_95_ci": _bootstrap_mean_interval(
                matched_reductions, 800_000 + intervention_n, bootstrap_replicates
            ),
            "mean_baseline_interventional_rmse_2000_observational_rows": float(np.mean(baseline_errors)),
            "mean_matched_baseline_interventional_rmse": float(np.mean(matched_baseline_errors)),
            "mean_intervention_supported_rmse": float(np.mean(supported_errors)),
            "mean_coefficient_error_l2": float(np.mean(coefficient_errors)),
            "per_seed_relative_rmse_reductions": reductions,
        })
    return {
        "design": {
            "seeds": seeds,
            "observational_samples": observational_samples,
            "intervention_sizes": sizes,
            "test_samples": test_samples,
            "bootstrap_replicates": bootstrap_replicates,
            "bootstrap_unit": "independent seed",
            "baseline": "OLS on observational transitions only (2000 rows)",
            "sample_matched_baseline": "OLS on observational transitions only, with same row count as intervention fit",
            "intervention_supported": "same OLS estimator on randomized-control transitions only, same row count as matched baseline",
            "primary_comparison": "sample-matched observational-only versus intervention-only OLS",
            "test": "separately seeded randomized-control transitions",
            "generator": "s[t+1]=0.7*s[t]+1.4*u[t]+2.0*z[t]+epsilon[t]",
        },
        "summaries": summaries,
        "per_seed": rows,
        "scope": "Synthetic one-step temporal system identification; not real-world control discovery.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=list(range(101, 131)))
    parser.add_argument("--observational-samples", type=int, default=2000)
    parser.add_argument("--intervention-sizes", nargs="+", type=int, default=[250, 1000, 4000])
    parser.add_argument("--test-samples", type=int, default=2000)
    parser.add_argument("--bootstrap-replicates", type=int, default=10000)
    parser.add_argument("--output")
    args = parser.parse_args()
    result = run_multiseed(
        args.seeds,
        observational_samples=args.observational_samples,
        intervention_sizes=args.intervention_sizes,
        test_samples=args.test_samples,
        bootstrap_replicates=args.bootstrap_replicates,
    )
    rendered = json.dumps(result, indent=2, allow_nan=False)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
