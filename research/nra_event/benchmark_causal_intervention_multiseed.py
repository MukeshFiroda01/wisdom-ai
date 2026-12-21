"""Multi-seed sensitivity audit for intervention-supported mechanism transfer.

Synthetic OLS transfer experiment only; this is not causal graph discovery.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

from research.nra_event.causal_intervention import (
    fit_linear_mechanism,
    generate_environment,
    rmse,
)


def _bootstrap_mean_interval(values: list[float], seed: int) -> list[float]:
    rng = np.random.default_rng(seed)
    data = np.asarray(values, dtype=np.float64)
    draws = rng.choice(data, size=(5000, data.size), replace=True).mean(axis=1)
    return [float(x) for x in np.quantile(draws, [0.025, 0.975])]


def run_multiseed_sensitivity(
    seeds: list[int],
    observational_samples: int,
    intervention_sizes: list[int],
    test_samples: int,
    confounder_strengths: list[float],
) -> dict[str, object]:
    if len(seeds) < 5 or len(set(seeds)) != len(seeds):
        raise ValueError("provide at least five distinct seeds")
    if observational_samples < 10 or test_samples < 10:
        raise ValueError("sample counts must be at least 10")
    if not intervention_sizes or any(n < 10 for n in intervention_sizes):
        raise ValueError("intervention sizes must be >= 10")
    if not confounder_strengths or any(
        not np.isfinite(x) or x <= 0 for x in confounder_strengths
    ):
        raise ValueError("confounder strengths must be finite and positive")

    rows: list[dict[str, object]] = []
    summaries: list[dict[str, object]] = []
    for strength in confounder_strengths:
        for intervention_n in intervention_sizes:
            baseline_errors: list[float] = []
            supported_errors: list[float] = []
            absolute_improvements: list[float] = []
            relative_improvements: list[float] = []
            for seed in seeds:
                observed = generate_environment(
                    observational_samples, seed, intervention_rate=0.0,
                    confounder_strength=strength,
                )
                intervention = generate_environment(
                    intervention_n, seed + 100_000, intervention_rate=1.0,
                    confounder_strength=strength,
                )
                test = generate_environment(
                    test_samples, seed + 200_000, intervention_rate=1.0,
                    confounder_strength=strength,
                )
                baseline = fit_linear_mechanism(observed.features, observed.target)
                combined_x = np.vstack((observed.features, intervention.features))
                combined_y = np.concatenate((observed.target, intervention.target))
                supported = fit_linear_mechanism(combined_x, combined_y)
                baseline_error = rmse(baseline.predict(test.features), test.target)
                supported_error = rmse(supported.predict(test.features), test.target)
                improvement = baseline_error - supported_error
                relative = improvement / baseline_error if baseline_error else 0.0
                baseline_errors.append(baseline_error)
                supported_errors.append(supported_error)
                absolute_improvements.append(improvement)
                relative_improvements.append(relative)
                rows.append({
                    "seed": seed,
                    "confounder_strength": strength,
                    "intervention_samples": intervention_n,
                    "baseline_interventional_rmse": baseline_error,
                    "intervention_supported_rmse": supported_error,
                    "absolute_rmse_reduction": improvement,
                    "relative_rmse_reduction": relative,
                    "baseline_coefficients": baseline.coefficients.tolist(),
                    "intervention_supported_coefficients": supported.coefficients.tolist(),
                })
            summaries.append({
                "confounder_strength": strength,
                "intervention_samples": intervention_n,
                "seed_count": len(seeds),
                "baseline_rmse_mean": float(np.mean(baseline_errors)),
                "supported_rmse_mean": float(np.mean(supported_errors)),
                "mean_absolute_rmse_reduction": float(np.mean(absolute_improvements)),
                "absolute_reduction_bootstrap_95": _bootstrap_mean_interval(
                    absolute_improvements, int(1000 * strength) + intervention_n
                ),
                "mean_relative_rmse_reduction": float(np.mean(relative_improvements)),
                "relative_reduction_bootstrap_95": _bootstrap_mean_interval(
                    relative_improvements, int(2000 * strength) + intervention_n
                ),
                "per_seed_relative_reductions": relative_improvements,
            })
    return {
        "design": {
            "seeds": seeds,
            "observational_samples": observational_samples,
            "intervention_sizes": intervention_sizes,
            "test_samples": test_samples,
            "confounder_strengths": confounder_strengths,
            "test_environment": "all test rows are randomized interventions on X0",
            "comparison": "same OLS estimator; baseline trained on observational rows; supported model trained on observational plus intervention rows",
            "bootstrap": "percentile interval for mean paired seed-level improvement; 5000 resamples",
        },
        "summaries": summaries,
        "per_seed": rows,
        "scope": "Synthetic known hidden-confounder linear generator only; no causal graph discovery or real-world domain transfer.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=list(range(101, 111)))
    parser.add_argument("--observational-samples", type=int, default=2000)
    parser.add_argument("--intervention-sizes", nargs="+", type=int, default=[250, 1000, 4000])
    parser.add_argument("--test-samples", type=int, default=2000)
    parser.add_argument("--confounder-strengths", nargs="+", type=float, default=[0.5, 1.0, 3.0, 8.0])
    parser.add_argument("--output")
    args = parser.parse_args()
    result = run_multiseed_sensitivity(
        args.seeds, args.observational_samples, args.intervention_sizes,
        args.test_samples, args.confounder_strengths,
    )
    rendered = json.dumps(result, indent=2, allow_nan=False)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(rendered + "\n")
    print(rendered)


if __name__ == "__main__":
    main()
