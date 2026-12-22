"""Paired sensitivity audit for contextual BIC variance-parameter accounting.

Compares the existing split score with an opt-in incremental penalty for the
extra regime-specific residual variance parameter. Both variants use identical
training/validation samples, candidate thresholds, local fit rules, and verifier.
No default scoring or frozen acceptance threshold is changed.
"""
from __future__ import annotations

import argparse
import json
from math import sqrt

import numpy as np

from research.nra_event.benchmark_contextual_robustness import _sample
from research.nra_event.benchmark_contextual_welch_heavy_tail import (
    ALPHA_SENSITIVITY, _matches_known_true_switch,
)
from research.nra_event.contextual_mean_verification import verify_contextual_mean_change
from research.nra_event.contextual_sparse_affine import (
    _discover_contextual_sparse_affine_map_with_global_model,
)


def _wilson(successes: int, total: int, z: float = 1.959963984540054):
    if total == 0:
        return None
    p = successes / total
    den = 1.0 + z * z / total
    center = (p + z * z / (2.0 * total)) / den
    radius = z * sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total)) / den
    return [max(0.0, center - radius), min(1.0, center + radius)]


def run(
    tasks_per_family: int = 20,
    seeds: tuple[int, ...] = (20261231, 20270101, 20270102, 20270103, 20270104),
    train_size: int = 500,
    validation_size: int = 2000,
    noise: float = 0.04,
) -> dict:
    if tasks_per_family < 1 or not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("positive task count and unique seeds required")
    variants = {
        "original_score": False,
        "separate_region_variance_penalty": True,
    }
    families = []
    for family in ("true_switch", "variance_only", "variance_distinct_correlated"):
        metrics = {
            name: {
                "proposed": 0, "abstained": 0, "tested": 0,
                "full_match": 0, "full_recovered": 0,
                "reasons": {}, "p_values": [], "per_seed": [],
            }
            for name in variants
        }
        paired = {
            "both_proposed": 0, "original_only": 0,
            "variance_penalty_only": 0, "neither_proposed": 0,
            "verifier_decision_disagreements_at_0_05": 0,
        }
        for seed in seeds:
            rng = np.random.default_rng(seed)
            seed_metrics = {
                name: {"proposed": 0, "abstained": 0, "tested": 0,
                       "full_match": 0, "full_recovered": 0,
                       "reasons": {}, "p_values": []}
                for name in variants
            }
            for _ in range(tasks_per_family):
                x_train, _, y_train = _sample(rng, family, train_size, noise)
                x_val, _, y_val = _sample(rng, family, validation_size, noise)
                examples = [(row, (float(y),)) for row, y in zip(x_train, y_train)]
                outcomes = {}
                for name, use_variance_penalty in variants.items():
                    candidate, reason, global_model = (
                        _discover_contextual_sparse_affine_map_with_global_model(
                            examples,
                            max_features=2,
                            minimum_improvement_bic=6.0,
                            separate_region_variance_penalty=use_variance_penalty,
                        )
                    )
                    item = seed_metrics[name]
                    aggregate = metrics[name]
                    if candidate is None or global_model is None:
                        item["abstained"] += 1
                        aggregate["abstained"] += 1
                        item["reasons"][reason] = item["reasons"].get(reason, 0) + 1
                        aggregate["reasons"][reason] = aggregate["reasons"].get(reason, 0) + 1
                        outcomes[name] = (False, None, False)
                        continue

                    item["proposed"] += 1
                    aggregate["proposed"] += 1
                    full_match = family == "true_switch" and _matches_known_true_switch(candidate)
                    item["full_match"] += int(full_match)
                    aggregate["full_match"] += int(full_match)
                    result = verify_contextual_mean_change(
                        global_model, candidate, x_val, y_val,
                        alpha=0.05, minimum_region_samples=20,
                    )
                    p_value = result.get("p_value")
                    if p_value is None or not np.isfinite(float(p_value)):
                        outcomes[name] = (True, None, full_match)
                        continue
                    p_value = float(p_value)
                    item["tested"] += 1
                    aggregate["tested"] += 1
                    item["p_values"].append(p_value)
                    aggregate["p_values"].append(p_value)
                    recovered = full_match and p_value < 0.05
                    item["full_recovered"] += int(recovered)
                    aggregate["full_recovered"] += int(recovered)
                    outcomes[name] = (True, p_value, full_match)

                original = outcomes["original_score"]
                corrected = outcomes["separate_region_variance_penalty"]
                if original[0] and corrected[0]:
                    paired["both_proposed"] += 1
                elif original[0]:
                    paired["original_only"] += 1
                elif corrected[0]:
                    paired["variance_penalty_only"] += 1
                else:
                    paired["neither_proposed"] += 1
                if original[1] is not None and corrected[1] is not None:
                    paired["verifier_decision_disagreements_at_0_05"] += int(
                        (original[1] < 0.05) != (corrected[1] < 0.05)
                    )

            for name, item in seed_metrics.items():
                metrics[name]["per_seed"].append({
                    "seed": seed,
                    "tasks_requested": tasks_per_family,
                    "candidate_proposed": item["proposed"],
                    "discovery_abstained": item["abstained"],
                    "abstention_reasons": item["reasons"],
                    "p_values_tested": item["tested"],
                    "full_mechanism_matches": item["full_match"] if family == "true_switch" else None,
                    "full_mechanism_recovered_at_0_05": item["full_recovered"] if family == "true_switch" else None,
                    "alpha_sensitivity": [
                        {"alpha": a, "accepted": sum(p < a for p in item["p_values"])}
                        for a in ALPHA_SENSITIVITY
                    ],
                })

        variant_results = {}
        requested = tasks_per_family * len(seeds)
        for name, item in metrics.items():
            proposed = item["proposed"]
            variant_results[name] = {
                "tasks_requested": requested,
                "candidate_proposed": proposed,
                "discovery_abstained": item["abstained"],
                "proposal_rate": proposed / requested,
                "abstention_reasons": item["reasons"],
                "full_mechanism_matches": item["full_match"] if family == "true_switch" else None,
                "full_mechanism_recovered_at_0_05": item["full_recovered"] if family == "true_switch" else None,
                "full_mechanism_recovery_rate_among_requested": (
                    item["full_recovered"] / requested if requested else None
                ) if family == "true_switch" else None,
                "alpha_sensitivity": [
                    {
                        "alpha": a,
                        "accepted": sum(p < a for p in item["p_values"]),
                        "tested": len(item["p_values"]),
                        "acceptance_rate_among_tested": (
                            sum(p < a for p in item["p_values"]) / len(item["p_values"])
                            if item["p_values"] else None
                        ),
                        "wilson_95_task_level": _wilson(
                            sum(p < a for p in item["p_values"]), len(item["p_values"])
                        ),
                    }
                    for a in ALPHA_SENSITIVITY
                ],
                "per_seed": item["per_seed"],
            }
        families.append({"family": family, "variants": variant_results, "paired_comparison": paired})

    return {
        "protocol": {
            "seeds": list(seeds), "tasks_per_family_per_seed": tasks_per_family,
            "train_size": train_size, "validation_size": validation_size,
            "noise_distribution": "standardized Student-t, df=3",
            "context_correlation": 0.85,
            "same_train_and_validation_samples_for_both_variants": True,
            "original_score": "sum of local sparse-affine BICs plus log(n) threshold penalty",
            "sensitivity_score": "original score plus outputs * (log(n_lower) + log(n_upper) - log(n)), the incremental BIC penalty for one extra regime-specific residual variance per output",
            "candidate_logic_and_verifier_unchanged": True,
            "no_thresholds_or_acceptance_floors_changed": True,
        },
        "families": families,
        "limitations": [
            "Exploratory BIC-model sensitivity only; not a confirmatory gate run.",
            "Gaussian BIC remains a model approximation under Student-t noise.",
            "Task-level Wilson intervals do not account for seed clustering.",
            "A separate-variance model is one explicit assumption; a shared-variance likelihood is a different model and should be tested separately.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks-per-family", type=int, default=20)
    parser.add_argument("--seeds", type=int, nargs="+", default=[20261231, 20270101, 20270102, 20270103, 20270104])
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--validation-size", type=int, default=2000)
    parser.add_argument("--noise", type=float, default=0.04)
    args = parser.parse_args()
    print(json.dumps(run(
        tasks_per_family=args.tasks_per_family, seeds=tuple(args.seeds),
        train_size=args.train_size, validation_size=args.validation_size,
        noise=args.noise,
    ), indent=2))
