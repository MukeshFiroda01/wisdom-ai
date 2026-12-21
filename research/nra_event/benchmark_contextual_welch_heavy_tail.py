"""Measure the actual held-out Welch gate under heavy-tailed correlated controls.

Unlike the proposal-only stress benchmark, this runs the discovered candidate
through verify_contextual_mean_change on a fresh validation sample. Training
selects the candidate feature and threshold; validation is used only once for
the residual-mean test. Each task contributes at most one candidate.
"""
from __future__ import annotations

import argparse
import json
from math import sqrt

import numpy as np

from research.nra_event.benchmark_contextual_robustness import _sample, _predict
from research.nra_event.contextual_mean_verification import verify_contextual_mean_change
from research.nra_event.contextual_sparse_affine import discover_contextual_sparse_affine_map
from research.nra_event.noisy_sparse_affine_discovery import discover_noisy_sparse_affine_map


# Predeclared sensitivity points; selecting one still requires a separate locked confirmation set.
ALPHA_SENSITIVITY = (0.05, 0.02, 0.01, 0.005, 0.001, 0.0005, 0.0001)


def _wilson(successes: int, total: int, z: float = 1.959963984540054) -> list[float] | None:
    if total <= 0:
        return None
    p = successes / total
    denom = 1.0 + z * z / total
    center = (p + z * z / (2.0 * total)) / denom
    radius = z * sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total)) / denom
    return [max(0.0, center - radius), min(1.0, center + radius)]


def run(
    tasks_per_family: int = 100,
    seeds: tuple[int, ...] = (20261231, 20270101, 20270102, 20270103, 20270104),
    train_size: int = 500,
    validation_size: int = 2000,
    noise: float = 0.04,
    alpha: float = 0.05,
) -> dict:
    if tasks_per_family < 1 or not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("tasks and unique seeds must be positive")
    if train_size < 60 or validation_size < 40 or noise <= 0 or not 0 < alpha < 1:
        raise ValueError("invalid sample sizes, noise, or alpha")

    families = []
    for family in ("true_switch", "variance_only", "variance_distinct_correlated"):
        proposed = abstained = tested = unavailable = accepted = 0
        exact_feature = exact_feature_accepted = 0
        selected_features: list[int] = []
        p_values: list[float] = []
        per_seed = []

        for seed in seeds:
            rng = np.random.default_rng(seed)
            seed_proposed = seed_abstained = seed_tested = seed_unavailable = 0
            seed_accepted = seed_exact = seed_exact_accepted = 0
            seed_features: list[int] = []
            seed_p_values: list[float] = []

            for _ in range(tasks_per_family):
                x_train, _, y_train = _sample(rng, family, train_size, noise)
                x_val, _, y_val = _sample(rng, family, validation_size, noise)
                examples = [(row, (float(y),)) for row, y in zip(x_train, y_train)]
                candidate = discover_contextual_sparse_affine_map(
                    examples, max_features=2, minimum_improvement_bic=6.0
                )
                global_model = discover_noisy_sparse_affine_map(examples, max_features=2)
                if candidate is None or global_model is None:
                    abstained += 1
                    seed_abstained += 1
                    continue

                proposed += 1
                seed_proposed += 1
                feature = int(candidate.context_feature)
                selected_features.append(feature)
                seed_features.append(feature)
                expected_feature = 0 if family == "true_switch" else None
                is_exact = expected_feature is not None and feature == expected_feature
                exact_feature += int(is_exact)
                seed_exact += int(is_exact)

                result = verify_contextual_mean_change(
                    global_model, candidate, x_val, y_val,
                    alpha=alpha, minimum_region_samples=20,
                )
                p_value = result.get("p_value")
                if p_value is None or not np.isfinite(float(p_value)):
                    unavailable += 1
                    seed_unavailable += 1
                    continue

                tested += 1
                seed_tested += 1
                p_values.append(float(p_value))
                seed_p_values.append(float(p_value))
                if bool(result["accepted"]):
                    accepted += 1
                    seed_accepted += 1
                    if is_exact:
                        exact_feature_accepted += 1
                        seed_exact_accepted += 1

            per_seed.append({
                "seed": seed,
                "tasks_requested": tasks_per_family,
                "candidate_proposed": seed_proposed,
                "discovery_abstained": seed_abstained,
                "p_values_tested": seed_tested,
                "p_values_unavailable": seed_unavailable,
                "verifier_accepted": seed_accepted,
                "exact_true_gate_proposed": seed_exact if family == "true_switch" else None,
                "exact_true_gate_accepted": seed_exact_accepted if family == "true_switch" else None,
                "selected_feature_counts": {
                    str(f): seed_features.count(f) for f in sorted(set(seed_features))
                },
                "p_value_median": float(np.median(seed_p_values)) if seed_p_values else None,
                "alpha_sensitivity": [
                    {"alpha": alpha, "accepted": sum(p < alpha for p in seed_p_values)}
                    for alpha in ALPHA_SENSITIVITY
                ],
            })

        families.append({
            "family": family,
            "tasks_requested": tasks_per_family * len(seeds),
            "candidate_proposed": proposed,
            "discovery_abstained": abstained,
            "candidate_proposal_rate": proposed / (tasks_per_family * len(seeds)),
            "selected_feature_counts": {
                str(f): selected_features.count(f) for f in sorted(set(selected_features))
            },
            "p_values_tested": tested,
            "p_values_unavailable": unavailable,
            "verifier_accepted": accepted,
            "verifier_acceptance_rate_among_proposed": accepted / proposed if proposed else None,
            "verifier_acceptance_wilson_95_among_proposed": _wilson(accepted, proposed),
            "verifier_acceptance_rate_among_tested": accepted / tested if tested else None,
            "verifier_acceptance_wilson_95_among_tested": _wilson(accepted, tested),
            "exact_true_gate_proposed": exact_feature if family == "true_switch" else None,
            "exact_true_gate_accepted": exact_feature_accepted if family == "true_switch" else None,
            "true_gate_detection_rate_among_exact_proposals": (
                exact_feature_accepted / exact_feature if exact_feature else None
            ) if family == "true_switch" else None,
            "p_value_median": float(np.median(p_values)) if p_values else None,
            "alpha_sensitivity": [
                {
                    "alpha": alpha,
                    "accepted": sum(p < alpha for p in p_values),
                    "tested": len(p_values),
                    "acceptance_rate": sum(p < alpha for p in p_values) / len(p_values) if p_values else None,
                    "wilson_95": _wilson(sum(p < alpha for p in p_values), len(p_values)),
                }
                for alpha in ALPHA_SENSITIVITY
            ],
            "per_seed": per_seed,
        })

    return {
        "seeds": list(seeds),
        "tasks_per_family_per_seed": tasks_per_family,
        "train_size": train_size,
        "validation_size": validation_size,
        "noise": noise,
        "noise_distribution": "standardized Student-t, df=3",
        "correlated_context_features": [0, 5],
        "correlation": 0.85,
        "alpha_predeclared": alpha,
        "validation_protocol": (
            "Candidate and global model fitted on training data only; one candidate "
            "split tested once on independently generated validation data; no test "
            "labels used. One candidate maximum per task."
        ),
        "families": families,
        "interpretation": (
            "Proposal rates measure candidate generation. Verifier acceptance "
            "rates measure the held-out residual-mean gate. These are reported "
            "separately; neither alone proves exact primitive recovery."
        ),
        "limitations": [
            "Synthetic six-dimensional sparse-affine families only.",
            "Five seed values and task-level Wilson intervals do not replace a broader domain-level replication.",
            "Welch calibration remains model-based; this benchmark tests one heavy-tailed correlated design.",
            "Alpha sensitivity reuses the same validation p-values and is exploratory calibration, not independent confirmation of a selected alpha.",
            "A false acceptance is a verifier acceptance on a known no-mean-switch family.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks-per-family", type=int, default=100)
    parser.add_argument("--seeds", type=int, nargs="+", default=[20261231, 20270101, 20270102, 20270103, 20270104])
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--validation-size", type=int, default=2000)
    parser.add_argument("--noise", type=float, default=0.04)
    parser.add_argument("--alpha", type=float, default=0.05)
    args = parser.parse_args()
    print(json.dumps(run(
        tasks_per_family=args.tasks_per_family,
        seeds=tuple(args.seeds),
        train_size=args.train_size,
        validation_size=args.validation_size,
        noise=args.noise,
        alpha=args.alpha,
    ), indent=2))
