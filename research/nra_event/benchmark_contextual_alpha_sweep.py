"""Predeclared alpha-sensitivity audit for contextual primitive verification.

The candidate and global models are fit only on training observations. One
candidate-selected region split is tested on an independent validation sample.
The same p-values are evaluated at every alpha, so the sweep does not refit or
select a threshold after looking at a different validation sample.

This measures false-acceptance rate on a variance-only null, not the overall
false-discovery proportion in an unknown deployment mixture.
"""
from __future__ import annotations

import argparse
import json
from math import sqrt

import numpy as np

from research.nra_event.benchmark_contextual_validation import _make_task
from research.nra_event.contextual_mean_verification import verify_contextual_mean_change
from research.nra_event.contextual_sparse_affine import discover_contextual_sparse_affine_map
from research.nra_event.noisy_sparse_affine_discovery import discover_noisy_sparse_affine_map


DEFAULT_ALPHAS = (0.05, 0.02, 0.01, 0.005, 0.001)


def _wilson(successes: int, total: int, z: float = 1.959963984540054) -> list[float] | None:
    if total <= 0:
        return None
    p = successes / total
    denominator = 1.0 + z * z / total
    center = (p + z * z / (2.0 * total)) / denominator
    radius = z * sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total)) / denominator
    return [max(0.0, center - radius), min(1.0, center + radius)]



def _seed_cluster_bootstrap_ratio_ci(
    per_seed: list[dict],
    alpha_index: int,
    denominator_key: str,
    *,
    replicates: int = 5000,
    seed: int = 731942,
) -> list[float] | None:
    """Percentile CI by resampling whole seeds, preserving within-seed dependence."""
    if not per_seed or replicates < 100:
        return None
    pairs = [
        (
            int(row["alpha_results"][alpha_index]["accepted"]),
            int(row[denominator_key]),
        )
        for row in per_seed
    ]
    if sum(denominator for _, denominator in pairs) == 0:
        return None
    rng = np.random.default_rng(seed)
    estimates = np.empty(replicates, dtype=float)
    n = len(pairs)
    for index in range(replicates):
        selected = rng.integers(0, n, size=n)
        numerator = sum(pairs[j][0] for j in selected)
        denominator = sum(pairs[j][1] for j in selected)
        estimates[index] = numerator / denominator if denominator else np.nan
    finite = estimates[np.isfinite(estimates)]
    if not len(finite):
        return None
    lower, upper = np.quantile(finite, (0.025, 0.975))
    return [float(lower), float(upper)]


def run(
    tasks_per_family: int = 100,
    seeds: int = 5,
    train_size: int = 350,
    validation_size: int = 1000,
    alphas: tuple[float, ...] = DEFAULT_ALPHAS,
) -> dict:
    if tasks_per_family < 1 or seeds < 1 or min(train_size, validation_size) < 2:
        raise ValueError("task/seed counts and sample sizes must be positive")
    if not alphas or any(not 0.0 < alpha < 1.0 for alpha in alphas):
        raise ValueError("alphas must be a non-empty sequence in (0, 1)")
    if len(set(alphas)) != len(alphas):
        raise ValueError("alphas must be unique")

    families = []
    for family in ("true_switch", "variance_only"):
        p_values: list[float] = []
        correct_context_p_values: list[float] = []
        context_threshold_abs_errors: list[float] = []
        per_seed = []
        proposed_total = 0
        abstained_total = 0
        p_value_unavailable_total = 0
        correct_context_total = 0

        for seed_index in range(seeds):
            seed = 20261230 + seed_index
            rng = np.random.default_rng(seed)
            seed_p_values: list[float] = []
            seed_correct_context_p_values: list[float] = []
            seed_context_threshold_abs_errors: list[float] = []
            seed_proposed = 0
            seed_abstained = 0
            seed_p_value_unavailable = 0
            seed_correct_context = 0

            for _ in range(tasks_per_family):
                x_train, _, y_train = _make_task(rng, family, train_size, 0.04)
                x_val, _, y_val = _make_task(rng, family, validation_size, 0.04)
                pairs = [(row, (float(value),)) for row, value in zip(x_train, y_train)]
                candidate = discover_contextual_sparse_affine_map(
                    pairs, max_features=2, minimum_improvement_bic=6.0
                )
                global_model = discover_noisy_sparse_affine_map(pairs, max_features=2)
                if candidate is None or global_model is None:
                    abstained_total += 1
                    seed_abstained += 1
                    continue

                proposed_total += 1
                seed_proposed += 1
                if family == "true_switch" and candidate.context_feature == 0:
                    correct_context_total += 1
                    seed_correct_context += 1
                    threshold_error = abs(float(candidate.threshold))
                    context_threshold_abs_errors.append(threshold_error)
                    seed_context_threshold_abs_errors.append(threshold_error)

                verification = verify_contextual_mean_change(
                    global_model, candidate, x_val, y_val,
                    alpha=0.05, minimum_region_samples=20,
                )
                p_value = verification.get("p_value")
                if p_value is not None and np.isfinite(float(p_value)):
                    p_values.append(float(p_value))
                    seed_p_values.append(float(p_value))
                    if family == "true_switch" and candidate.context_feature == 0:
                        correct_context_p_values.append(float(p_value))
                        seed_correct_context_p_values.append(float(p_value))
                else:
                    p_value_unavailable_total += 1
                    seed_p_value_unavailable += 1

            per_seed.append({
                "seed": seed,
                "candidate_proposed": seed_proposed,
                "discovery_abstained": seed_abstained,
                "correct_context_feature_0": (
                    seed_correct_context if family == "true_switch" else None
                ),
                "p_values_recorded": len(seed_p_values),
                "p_value_unavailable": seed_p_value_unavailable,
                "context_feature_0_candidates": seed_correct_context if family == "true_switch" else None,
                "median_abs_threshold_error_when_feature_0": (
                    float(np.median(seed_context_threshold_abs_errors))
                    if seed_context_threshold_abs_errors else None
                ),
                "alpha_results": [
                    {
                        "alpha": alpha,
                        "accepted": sum(p < alpha for p in seed_p_values),
                        "acceptance_rate_among_proposed": (
                            sum(p < alpha for p in seed_p_values) / seed_proposed
                            if seed_proposed else None
                        ),
                        "acceptance_rate_among_tested": (
                            sum(p < alpha for p in seed_p_values) / len(seed_p_values)
                            if seed_p_values else None
                        ),
                        "acceptance_rate_given_correct_context_feature_0": (
                            sum(p < alpha for p in seed_correct_context_p_values)
                            / len(seed_correct_context_p_values)
                            if family == "true_switch" and seed_correct_context_p_values else None
                        ),
                    }
                    for alpha in alphas
                ],
            })

        alpha_results = []
        for alpha in alphas:
            accepted = sum(p < alpha for p in p_values)
            alpha_results.append({
                "alpha": alpha,
                "accepted": accepted,
                "candidate_proposed": proposed_total,
                "p_values_tested": len(p_values),
                "p_value_unavailable": p_value_unavailable_total,
                "acceptance_rate_among_tested": (
                    accepted / len(p_values) if p_values else None
                ),
                "acceptance_rate_wilson_95_among_tested": _wilson(accepted, len(p_values)),
                "false_acceptance_rate_on_null": (
                    accepted / proposed_total if family == "variance_only" and proposed_total else None
                ),
                "verification_acceptance_rate_among_proposed": (
                    accepted / proposed_total if proposed_total else None
                ),
                "verification_acceptance_rate_given_correct_context_feature_0": (
                    sum(p < alpha for p in correct_context_p_values) / len(correct_context_p_values)
                    if family == "true_switch" and correct_context_p_values else None
                ),
                "acceptance_rate_wilson_95": _wilson(accepted, proposed_total),
                "seed_cluster_bootstrap_95_among_proposed": _seed_cluster_bootstrap_ratio_ci(
                    per_seed, len(alpha_results), "candidate_proposed",
                    seed=731942 + len(alpha_results),
                ),
                "seed_cluster_bootstrap_95_among_tested": _seed_cluster_bootstrap_ratio_ci(
                    per_seed, len(alpha_results), "p_values_recorded",
                    seed=841271 + len(alpha_results),
                ),
            })

        families.append({
            "family": family,
            "true_mean_switch": family == "true_switch",
            "tasks_requested": tasks_per_family * seeds,
            "candidate_proposed": proposed_total,
            "discovery_abstained": abstained_total,
            "p_values_tested": len(p_values),
            "p_value_unavailable": p_value_unavailable_total,
            "correct_context_feature_0_among_proposed": (
                correct_context_total if family == "true_switch" else None
            ),
            "median_abs_threshold_error_when_feature_0": (
                float(np.median(context_threshold_abs_errors))
                if context_threshold_abs_errors else None
            ),
            "alpha_results": alpha_results,
            "per_seed": per_seed,
        })

    return {
        "seeds": seeds,
        "tasks_per_family_per_seed": tasks_per_family,
        "train_size": train_size,
        "validation_size": validation_size,
        "alphas_predeclared": list(alphas),
        "selection_boundary": (
            "Candidate and global models are fit on training data only. One fixed "
            "candidate split is evaluated on independent validation data. The "
            "same p-values are thresholded at all predeclared alpha values."
        ),
        "interpretation": (
            "The variance_only acceptance rate estimates false-acceptance rate "
            "for this synthetic null family. It is not the overall false-discovery "
            "proportion across an unknown mixture of true and null candidates."
        ),
        "limitations": [
            "Only two synthetic sparse-affine task families.",
            "Task-level Wilson intervals do not account for seed clustering.",
            "The verifier computes a two-sided Student-t reference p-value using Welch-Satterthwaite degrees of freedom; validity remains model-based and is not distribution-free.",
            "Candidates without a finite p-value are counted separately; proposal-level rates treat them as non-acceptances, while tested-only rates use only candidates with valid p-values.",
            "A single candidate split is tested per task; multi-candidate validation workflows need separate multiplicity control.",
            "Choosing an alpha after inspecting this sweep requires a separate locked confirmatory dataset; the sweep itself is sensitivity analysis, not confirmatory evidence for the selected threshold.",
            "Passing this calibration experiment alone cannot pass G1 or establish performance on independent domains.",
        ],
        "results": families,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks-per-family", type=int, default=100)
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--train-size", type=int, default=350)
    parser.add_argument("--validation-size", type=int, default=1000)
    args = parser.parse_args()
    print(json.dumps(run(
        tasks_per_family=args.tasks_per_family,
        seeds=args.seeds,
        train_size=args.train_size,
        validation_size=args.validation_size,
    ), indent=2))
