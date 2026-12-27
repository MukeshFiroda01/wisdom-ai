"""G1 null-control correlation-strength sensitivity sweep.

Paired by seed and task index across rho values. Candidate selection uses only
training observations; the verifier sees a separate validation sample. This is
a diagnostic of predictor collinearity, not a frozen G1 acceptance run.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

import numpy as np

from research.nra_event.benchmark_contextual_alternative_nulls import _sample
from research.nra_event.contextual_mean_verification import verify_contextual_mean_change
from research.nra_event.contextual_sparse_affine import (
    _discover_contextual_sparse_affine_map_with_global_model,
)

DEFAULT_SEEDS = tuple(range(20261201, 20261231))
DEFAULT_CORRELATIONS = (0.0, 0.5, 0.8, 0.95, 0.99, 1.0)
DEFAULT_FAMILIES = ("heteroskedastic_independent", "high_dimensional_selection")


def _ratio_ci(numerators: Sequence[int], denominators: Sequence[int], seed: int, replicates: int = 20000):
    num = np.asarray(numerators, dtype=float)
    den = np.asarray(denominators, dtype=float)
    if num.ndim != 1 or den.shape != num.shape or len(num) < 2:
        raise ValueError("paired seed counts are required")
    if np.any(num < 0) or np.any(den < num) or not np.isfinite(num).all() or not np.isfinite(den).all():
        raise ValueError("invalid count vectors")
    if den.sum() == 0:
        return {"estimate": None, "seed_cluster_95_ci": None, "valid_fraction": 0.0}
    estimate = float(num.sum() / den.sum())
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(num), size=(replicates, len(num)))
    draw_den = den[indices].sum(axis=1)
    valid = draw_den > 0
    if valid.mean() < 0.95:
        return {"estimate": estimate, "seed_cluster_95_ci": None, "valid_fraction": float(valid.mean())}
    draw_num = num[indices].sum(axis=1)
    ratios = draw_num[valid] / draw_den[valid]
    return {
        "estimate": estimate,
        "seed_cluster_95_ci": [float(v) for v in np.quantile(ratios, [0.025, 0.975])],
        "valid_fraction": float(valid.mean()),
    }


def run(
    seeds: Sequence[int] = DEFAULT_SEEDS,
    correlations: Sequence[float] = DEFAULT_CORRELATIONS,
    families: Sequence[str] = DEFAULT_FAMILIES,
    tasks_per_family: int = 10,
    train_size: int = 500,
    validation_size: int = 2000,
    noise: float = 0.04,
    alpha: float = 0.05,
) -> dict:
    if len(seeds) < 2 or len(set(seeds)) != len(seeds) or any(type(s) is not int for s in seeds):
        raise ValueError("at least two unique integer seeds are required")
    if not correlations or len(set(correlations)) != len(correlations):
        raise ValueError("correlations must be non-empty and unique")
    if any(not isinstance(r, (int, float)) or isinstance(r, bool) or not np.isfinite(r) or not 0 <= r <= 1 for r in correlations):
        raise ValueError("correlations must be finite values in [0, 1]")
    allowed = {"heteroskedastic_independent", "high_dimensional_selection"}
    if not families or len(set(families)) != len(families) or any(f not in allowed for f in families):
        raise ValueError("families must be a non-empty unique subset of the predeclared null families")
    if type(tasks_per_family) is not int or tasks_per_family < 1:
        raise ValueError("tasks_per_family must be a positive integer")
    if train_size < 60 or validation_size < 40 or noise <= 0 or not 0 < alpha < 1:
        raise ValueError("invalid sample sizes, noise, or alpha")

    results = []
    for family_index, family in enumerate(families):
        for rho_index, rho in enumerate(correlations):
            per_seed = []
            for seed in seeds:
                counts = {"requested": 0, "proposed": 0, "tested": 0, "accepted": 0, "unavailable": 0}
                selected_features: dict[str, int] = {}
                for task_index in range(tasks_per_family):
                    # Same deterministic seed per (seed, family, task) across rho:
                    # the correlation intervention is the only intended change.
                    task_seed = seed * 1_000_003 + family_index * 10_007 + task_index
                    rng = np.random.default_rng(task_seed)
                    xt, yt = _sample(
                        rng, family, train_size, noise,
                        correlation_x0_x5=float(rho), correlation_x1_x6=float(rho),
                    )
                    xv, yv = _sample(
                        rng, family, validation_size, noise,
                        correlation_x0_x5=float(rho), correlation_x1_x6=float(rho),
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
                    p = verified.get("p_value")
                    if p is None or not np.isfinite(float(p)):
                        counts["unavailable"] += 1
                    else:
                        counts["tested"] += 1
                        counts["accepted"] += int(float(p) < alpha)
                per_seed.append({"seed": seed, **counts})
            requested = [row["requested"] for row in per_seed]
            proposed = [row["proposed"] for row in per_seed]
            tested = [row["tested"] for row in per_seed]
            accepted = [row["accepted"] for row in per_seed]
            results.append({
                "family": family,
                "predictor_correlation_rho": float(rho),
                "tasks_requested": int(sum(requested)),
                "candidate_proposals": int(sum(proposed)),
                "verifier_tests": int(sum(tested)),
                "verifier_unavailable": int(sum(row["unavailable"] for row in per_seed)),
                "false_accepts": int(sum(accepted)),
                "proposal_rate": _ratio_ci(proposed, requested, 20269000 + rho_index + family_index * 100),
                "false_accept_rate_among_all_null_tasks": _ratio_ci(accepted, requested, 20269100 + rho_index + family_index * 100),
                "false_accept_rate_among_verifier_tested": _ratio_ci(accepted, tested, 20269200 + rho_index + family_index * 100),
                "selected_context_feature_counts": selected_features,
                "per_seed": per_seed,
            })
    return {
        "protocol": {
            "purpose": "collinearity sensitivity diagnostic on two predeclared null families",
            "seeds": list(seeds),
            "seed_count": len(seeds),
            "tasks_per_family_per_seed_per_rho": tasks_per_family,
            "families": list(families),
            "correlation_grid": [float(r) for r in correlations],
            "both_correlated_predictor_pairs_set_to_same_rho": True,
            "train_size": train_size,
            "validation_size": validation_size,
            "noise_scale": noise,
            "alpha": alpha,
            "candidate_max_features": 2,
            "minimum_improvement_bic": 6.0,
            "candidate_selection_training_only": True,
            "verification_uses_separate_validation_sample": True,
            "paired_design": "same seed/family/task RNG across rho values; only predictor correlation changes",
            "bootstrap_unit": "seed cluster",
            "bootstrap_replicates": 20000,
            "total_requested_tasks": len(seeds) * tasks_per_family * len(families) * len(correlations),
        },
        "results": results,
        "interpretation_limit": "Synthetic null stress diagnostic only. rho=1 makes paired features exactly collinear, so feature attribution is not identifiable. This does not pass or alter the frozen G1 criteria.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=list(DEFAULT_SEEDS))
    parser.add_argument("--correlations", nargs="+", type=float, default=list(DEFAULT_CORRELATIONS))
    parser.add_argument("--families", nargs="+", default=list(DEFAULT_FAMILIES))
    parser.add_argument("--tasks-per-family", type=int, default=10)
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--validation-size", type=int, default=2000)
    parser.add_argument("--noise", type=float, default=0.04)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = run(
        args.seeds, args.correlations, args.families, args.tasks_per_family,
        args.train_size, args.validation_size, args.noise, args.alpha,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(payload["protocol"], indent=2))
