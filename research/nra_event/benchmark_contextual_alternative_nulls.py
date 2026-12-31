"""Predeclared alternative-null and abstention audit for G1.

This is a stress/sensitivity study, not a gate pass. Every candidate is selected
on training data; the primary verifier uses an independent validation sample.
A deliberately invalid train-reuse diagnostic quantifies selection optimism.
"""
from __future__ import annotations

import argparse
import json
from math import sqrt

import numpy as np

from research.nra_event.contextual_mean_verification import verify_contextual_mean_change
from research.nra_event.contextual_sparse_affine import (
    _discover_contextual_sparse_affine_map_with_global_model,
)

FAMILIES = (
    "true_switch",
    "homoskedastic_correlated",
    "heteroskedastic_independent",
    "heteroskedastic_correlated",
    "smooth_nonlinear",
    "heavy_tail_contamination",
    "high_dimensional_selection",
    "wide_null_selection",
)


def _sample(
    rng: np.random.Generator,
    family: str,
    n: int,
    noise: float,
    *,
    correlation_x0_x5: float = 0.95,
    correlation_x1_x6: float = 0.90,
    feature_count: int = 12,
):
    # Correlated predictors deliberately create support and context ambiguity.
    if not (0.0 <= correlation_x0_x5 <= 1.0 and 0.0 <= correlation_x1_x6 <= 1.0):
        raise ValueError("predictor correlations must be in [0, 1]")
    if type(feature_count) is not int or feature_count < 12:
        raise ValueError("feature_count must be an integer >= 12")
    # Draw the 12 core predictors and response noise before adding nuisance
    # dimensions. Reusing the same task seed across p therefore gives common
    # random numbers for all core features and labels, making dimension deltas
    # genuinely paired rather than merely sharing seed identifiers.
    x_core = rng.normal(size=(n, 12))
    x_core[:, 5] = correlation_x0_x5 * x_core[:, 0] + sqrt(1.0 - correlation_x0_x5**2) * x_core[:, 5]
    x_core[:, 6] = correlation_x1_x6 * x_core[:, 1] + sqrt(1.0 - correlation_x1_x6**2) * x_core[:, 6]
    base = 0.8 + 1.4 * x_core[:, 1] - 0.6 * x_core[:, 3]
    if family == "true_switch":
        lower = 1.2 + 2.0 * x_core[:, 1] - 0.5 * x_core[:, 3]
        upper = -0.7 - 1.5 * x_core[:, 2] + 0.8 * x_core[:, 4]
        mean = np.where(x_core[:, 0] <= 0.0, lower, upper)
        eps = rng.standard_t(3, n) / sqrt(3.0)
        y = mean + noise * eps
    elif family == "homoskedastic_correlated":
        y = base + noise * rng.normal(size=n)
    elif family == "heteroskedastic_independent":
        scale = np.where(x_core[:, 0] <= 0.0, noise, noise * 8.0)
        y = base + scale * rng.standard_t(3, n) / sqrt(3.0)
    elif family == "heteroskedastic_correlated":
        scale = np.where(x_core[:, 5] <= 0.0, noise, noise * 8.0)
        y = base + scale * rng.standard_t(3, n) / sqrt(3.0)
    elif family == "smooth_nonlinear":
        y = base + 0.35 * np.tanh(1.5 * x_core[:, 0]) + noise * rng.standard_t(3, n) / sqrt(3.0)
    elif family == "heavy_tail_contamination":
        eps = rng.normal(size=n)
        contaminated = rng.random(n) < 0.03
        eps[contaminated] *= 25.0
        y = base + noise * eps
    elif family in {"high_dimensional_selection", "wide_null_selection"}:
        # Null response has no context switch; many correlated split candidates
        # create a deliberate feature/threshold selection challenge.
        y = 0.2 + 0.15 * x_core[:, 1] + noise * rng.standard_t(3, n) / sqrt(3.0)
    else:
        raise ValueError(f"unknown family: {family}")
    if feature_count > 12:
        nuisance = rng.normal(size=(n, feature_count - 12))
        x = np.concatenate((x_core, nuisance), axis=1)
    else:
        x = x_core
    return x, y


def _wilson(k: int, n: int):
    if n <= 0:
        return None
    z = 1.959963984540054
    p = k / n
    d = 1 + z*z/n
    c = (p + z*z/(2*n))/d
    r = z*sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return [max(0.0, c-r), min(1.0, c+r)]



def _seed_cluster_interval(per_seed, *, tasks_per_seed: int, replicates: int, seed: int):
    """Bootstrap independent seeds, preserving all within-seed task dependence."""
    accepted = np.asarray([row["accepted"] for row in per_seed], dtype=np.float64)
    proposed = np.asarray([row["proposed"] for row in per_seed], dtype=np.float64)
    tested = np.asarray([row["tested"] for row in per_seed], dtype=np.float64)
    requested = np.full(len(per_seed), float(tasks_per_seed))
    rates = accepted / requested
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(per_seed), size=(replicates, len(per_seed)))
    all_task_draws = rates[indices].mean(axis=1)
    proposed_totals = proposed[indices].sum(axis=1)
    tested_totals = tested[indices].sum(axis=1)
    accepted_totals = accepted[indices].sum(axis=1)
    valid_proposed = proposed_totals > 0
    valid_tested = tested_totals > 0
    proposed_draws = accepted_totals[valid_proposed] / proposed_totals[valid_proposed]
    tested_draws = accepted_totals[valid_tested] / tested_totals[valid_tested]
    proposed_ci = (
        [float(x) for x in np.quantile(proposed_draws, [0.025, 0.975])]
        if valid_proposed.mean() >= 0.95 else None
    )
    tested_ci = (
        [float(x) for x in np.quantile(tested_draws, [0.025, 0.975])]
        if valid_tested.mean() >= 0.95 else None
    )
    return {
        "all_requested_mean": float(rates.mean()),
        "all_requested_95_ci": [float(x) for x in np.quantile(all_task_draws, [0.025, 0.975])],
        "among_proposed_pooled": float(accepted.sum() / proposed.sum()) if proposed.sum() else None,
        "among_proposed_95_ci": proposed_ci,
        "among_proposed_valid_bootstrap_fraction": float(valid_proposed.mean()),
        "among_tested_pooled": float(accepted.sum() / tested.sum()) if tested.sum() else None,
        "among_tested_95_ci": tested_ci,
        "among_tested_valid_bootstrap_fraction": float(valid_tested.mean()),
    }



def run(
    tasks_per_family: int = 20,
    seeds: tuple[int, ...] = tuple(range(20261231, 20261261)),
    train_size: int = 500,
    validation_size: int = 2000,
    noise: float = 0.04,
    alpha: float = 0.05,
    families: tuple[str, ...] = FAMILIES,
    bootstrap_replicates: int = 10_000,
):
    if tasks_per_family < 1 or not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("positive task count and unique seeds required")
    if train_size < 60 or validation_size < 40 or noise <= 0 or not 0 < alpha < 1:
        raise ValueError("invalid sample sizes, noise, or alpha")
    if type(bootstrap_replicates) is not int or bootstrap_replicates < 1000:
        raise ValueError("bootstrap_replicates must be an integer >= 1000")
    if not families or len(set(families)) != len(families) or any(name not in FAMILIES for name in families):
        raise ValueError("families must be a non-empty unique subset of the predeclared families")
    results = []
    for family in families:
        proposed = abstained = tested = unavailable = accepted = 0
        train_reuse_tested = train_reuse_accepted = 0
        reasons = {}
        per_seed = []
        for seed in seeds:
            rng = np.random.default_rng(seed)
            counts = {"proposed": 0, "abstained": 0, "tested": 0,
                      "unavailable": 0, "accepted": 0,
                      "train_reuse_tested": 0, "train_reuse_accepted": 0}
            seed_reasons = {}
            for _ in range(tasks_per_family):
                feature_count = 64 if family == "wide_null_selection" else 12
                xt, yt = _sample(rng, family, train_size, noise, feature_count=feature_count)
                xv, yv = _sample(rng, family, validation_size, noise, feature_count=feature_count)
                examples = [(row, (float(target),)) for row, target in zip(xt, yt)]
                candidate, reason, global_model = _discover_contextual_sparse_affine_map_with_global_model(
                    examples, max_features=2, minimum_improvement_bic=6.0
                )
                if candidate is None or global_model is None:
                    abstained += 1
                    counts["abstained"] += 1
                    reasons[reason] = reasons.get(reason, 0) + 1
                    seed_reasons[reason] = seed_reasons.get(reason, 0) + 1
                    continue
                proposed += 1
                counts["proposed"] += 1
                independent = verify_contextual_mean_change(
                    global_model, candidate, xv, yv, alpha=alpha, minimum_region_samples=20
                )
                p = independent.get("p_value")
                if p is None or not np.isfinite(float(p)):
                    unavailable += 1
                    counts["unavailable"] += 1
                else:
                    tested += 1
                    counts["tested"] += 1
                    if float(p) < alpha:
                        accepted += 1
                        counts["accepted"] += 1
                # Invalid, deliberately leaked comparator: same observations
                # selected the candidate and are now reused for verification.
                leaked = verify_contextual_mean_change(
                    global_model, candidate, xt, yt, alpha=alpha, minimum_region_samples=20
                )
                lp = leaked.get("p_value")
                if lp is not None and np.isfinite(float(lp)):
                    train_reuse_tested += 1
                    counts["train_reuse_tested"] += 1
                    if float(lp) < alpha:
                        train_reuse_accepted += 1
                        counts["train_reuse_accepted"] += 1
            for key in ("proposed", "abstained", "tested", "unavailable", "accepted",
                        "train_reuse_tested", "train_reuse_accepted"):
                if key in counts:
                    pass
            per_seed.append({"seed": seed, **counts, "abstention_reasons": seed_reasons})
        requested = tasks_per_family * len(seeds)
        cluster_interval = _seed_cluster_interval(
            per_seed, tasks_per_seed=tasks_per_family,
            replicates=bootstrap_replicates,
            seed=2026122900 + FAMILIES.index(family),
        )
        results.append({
            "family": family,
            "is_null_control": family != "true_switch",
            "tasks_requested": requested,
            "candidate_proposed": proposed,
            "discovery_abstained": abstained,
            "proposal_rate": proposed / requested,
            "abstention_reasons": reasons,
            "p_values_tested": tested,
            "p_values_unavailable": unavailable,
            "independent_verifier_accepts": accepted,
            "independent_acceptance_rate_among_proposed": accepted / proposed if proposed else None,
            "independent_acceptance_rate_among_tested": accepted / tested if tested else None,
            "independent_acceptance_wilson95_among_tested": _wilson(accepted, tested),
            "independent_acceptance_wilson95_among_proposed": _wilson(accepted, proposed),
            "independent_acceptance_rate_among_requested": accepted / requested,
            "independent_false_accept_rate_among_requested": (
                accepted / requested if family != "true_switch" else None
            ),
            "independent_false_accept_rate_among_tested": (
                accepted / tested if family != "true_switch" and tested else None
            ),
            "independent_acceptance_seed_cluster_mean_all_requested": cluster_interval["all_requested_mean"],
            "independent_acceptance_seed_cluster_95_ci_all_requested": cluster_interval["all_requested_95_ci"],
            "independent_acceptance_seed_cluster_acceptance_among_proposed": cluster_interval["among_proposed_pooled"],
            "independent_acceptance_seed_cluster_95_ci_among_proposed": cluster_interval["among_proposed_95_ci"],
            "independent_acceptance_seed_cluster_valid_fraction_among_proposed": cluster_interval["among_proposed_valid_bootstrap_fraction"],
            "independent_acceptance_seed_cluster_acceptance_among_tested": cluster_interval["among_tested_pooled"],
            "independent_acceptance_seed_cluster_95_ci_among_tested": cluster_interval["among_tested_95_ci"],
            "independent_acceptance_seed_cluster_valid_fraction_among_tested": cluster_interval["among_tested_valid_bootstrap_fraction"],
            "invalid_train_reuse_accepts": train_reuse_accepted,
            "invalid_train_reuse_tested": train_reuse_tested,
            "invalid_train_reuse_acceptance_rate": (
                train_reuse_accepted / train_reuse_tested if train_reuse_tested else None
            ),
            "per_seed": per_seed,
        })
    return {
        "protocol": {
            "seeds": list(seeds), "families": list(families), "tasks_per_family_per_seed": tasks_per_family,
            "train_size": train_size, "validation_size": validation_size,
            "alpha_predeclared": alpha, "noise_scale": noise,
            "max_features": 2, "minimum_improvement_bic": 6.0,
            "candidate_selection_uses_training_only": True,
            "primary_verification_uses_independent_validation": True,
            "train_reuse_is_invalid_selection_bias_diagnostic_only": True,
            "correlation_x0_x5": 0.95, "correlation_x1_x6": 0.90,
            "feature_count_by_family": {name: (64 if name == "wide_null_selection" else 12) for name in families},
            "seed_cluster_bootstrap_unit": "independent seed; all tasks from a seed resampled together",
            "seed_cluster_bootstrap_replicates": bootstrap_replicates,
            "no_frozen_threshold_or_gate_floor_changed": True,
        },
        "results": results,
        "limitations": [
            "Synthetic stress mechanisms; no claim of broad real-world null coverage.",
            "Wilson intervals are task-level descriptive intervals; seed-cluster intervals are the primary uncertainty summary.",
            "The leaked train-reuse comparator is intentionally invalid and is not a performance result.",
            "The legacy high_dimensional_selection family remains 12-dimensional; wide_null_selection is the separate 64-dimensional family.",
            "This is exploratory and does not establish G1 passage.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks-per-family", type=int, default=20)
    parser.add_argument("--seeds", type=int, nargs="+", default=list(range(20261231, 20261261)))
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--validation-size", type=int, default=2000)
    parser.add_argument("--noise", type=float, default=0.04)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--families", nargs="+", choices=FAMILIES, default=list(FAMILIES))
    parser.add_argument("--bootstrap-replicates", type=int, default=10_000)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks_per_family, tuple(args.seeds), args.train_size,
                         args.validation_size, args.noise, args.alpha,
                         tuple(args.families), args.bootstrap_replicates), indent=2))
