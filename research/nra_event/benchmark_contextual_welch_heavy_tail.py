"""Measure the actual held-out Welch gate under heavy-tailed correlated controls.

Unlike the proposal-only stress benchmark, this runs the discovered candidate
through verify_contextual_mean_change on a fresh validation sample. Training
selects the candidate feature and threshold; validation is used only once for
the residual-mean test. Each task contributes at most one candidate.
"""
from __future__ import annotations

import argparse
import json
from math import isfinite, sqrt

import numpy as np

from research.nra_event.benchmark_contextual_robustness import _sample, _predict
from research.nra_event.contextual_mean_verification import verify_contextual_mean_change
from research.nra_event.contextual_sparse_affine import _discover_contextual_sparse_affine_map_with_global_model


# Predeclared sensitivity points; selecting one still requires a separate locked confirmation set.
ALPHA_SENSITIVITY = (0.05, 0.02, 0.01, 0.005, 0.001, 0.0005, 0.0001)


# Diagnostic tolerances fixed before this benchmark is run. They are not the
# frozen G1 gate threshold; they define an interpretable parameter-recovery
# diagnostic for this synthetic generator (whose coefficients are O(1)).
THRESHOLD_ABS_TOLERANCE = 0.1
COEFFICIENT_ABS_TOLERANCE = 0.1


def _matches_known_true_switch(candidate) -> bool:
    """Check the full known synthetic mechanism, not just its gate feature."""
    if candidate.context_feature != 0:
        return False
    threshold = float(candidate.threshold)
    if not isfinite(threshold) or abs(threshold) > THRESHOLD_ABS_TOLERANCE:
        return False
    lower_rule = candidate.lower.outputs[0]
    upper_rule = candidate.upper.outputs[0]
    if lower_rule.features != (1, 3) or upper_rule.features != (2, 4):
        return False
    return bool(
        np.allclose(lower_rule.coefficients, (1.2, 2.0, -0.5),
                    rtol=0.0, atol=COEFFICIENT_ABS_TOLERANCE)
        and np.allclose(upper_rule.coefficients, (-0.7, -1.5, 0.8),
                        rtol=0.0, atol=COEFFICIENT_ABS_TOLERANCE)
    )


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
        full_mechanism_match = full_mechanism_recovered = 0
        abstention_reasons: dict[str, int] = {}
        selected_features: list[int] = []
        p_values: list[float] = []
        fallback_attempted = fallback_proposed = fallback_tested = 0
        fallback_unavailable = fallback_accepted = 0
        fallback_full_matches = fallback_full_recovered = 0
        fallback_reasons: dict[str, int] = {}
        fallback_p_values: list[float] = []
        per_seed = []

        for seed in seeds:
            rng = np.random.default_rng(seed)
            seed_proposed = seed_abstained = seed_tested = seed_unavailable = 0
            seed_accepted = seed_exact = seed_exact_accepted = 0
            seed_full_match = seed_full_recovered = 0
            seed_abstention_reasons: dict[str, int] = {}
            seed_features: list[int] = []
            seed_p_values: list[float] = []
            seed_fallback_attempted = seed_fallback_proposed = seed_fallback_tested = 0
            seed_fallback_unavailable = seed_fallback_accepted = 0
            seed_fallback_full_matches = seed_fallback_full_recovered = 0
            seed_fallback_reasons: dict[str, int] = {}
            seed_fallback_p_values: list[float] = []

            for _ in range(tasks_per_family):
                x_train, _, y_train = _sample(rng, family, train_size, noise)
                x_val, _, y_val = _sample(rng, family, validation_size, noise)
                examples = [(row, (float(y),)) for row, y in zip(x_train, y_train)]
                candidate, abstention_reason, global_model = _discover_contextual_sparse_affine_map_with_global_model(
                    examples, max_features=2, minimum_improvement_bic=6.0
                )
                if candidate is None or global_model is None:
                    abstained += 1
                    seed_abstained += 1
                    reason = abstention_reason if candidate is None else "global_model_recheck_failed"
                    abstention_reasons[reason] = abstention_reasons.get(reason, 0) + 1
                    seed_abstention_reasons[reason] = seed_abstention_reasons.get(reason, 0) + 1

                    # Diagnostic-only fallback: if the global sparse model
                    # abstained solely because equally good supports were
                    # ambiguous, retain the deterministic minimum-BIC model
                    # for the global baseline and retry contextual discovery.
                    # Local-region support ambiguity and all frozen thresholds
                    # remain unchanged.
                    if reason == "global_fit_failed":
                        fallback_attempted += 1
                        seed_fallback_attempted += 1
                        fallback_candidate, fallback_reason, fallback_global = (
                            _discover_contextual_sparse_affine_map_with_global_model(
                                examples,
                                max_features=2,
                                minimum_improvement_bic=6.0,
                                allow_ambiguous_global_baseline=True,
                            )
                        )
                        fallback_reasons[fallback_reason] = fallback_reasons.get(fallback_reason, 0) + 1
                        seed_fallback_reasons[fallback_reason] = seed_fallback_reasons.get(fallback_reason, 0) + 1
                        if fallback_candidate is not None and fallback_global is not None:
                            fallback_proposed += 1
                            seed_fallback_proposed += 1
                            fallback_full = (
                                family == "true_switch"
                                and _matches_known_true_switch(fallback_candidate)
                            )
                            fallback_full_matches += int(fallback_full)
                            seed_fallback_full_matches += int(fallback_full)
                            fallback_result = verify_contextual_mean_change(
                                fallback_global, fallback_candidate, x_val, y_val,
                                alpha=alpha, minimum_region_samples=20,
                            )
                            fallback_p = fallback_result.get("p_value")
                            if fallback_p is None or not np.isfinite(float(fallback_p)):
                                fallback_unavailable += 1
                                seed_fallback_unavailable += 1
                            else:
                                fallback_tested += 1
                                seed_fallback_tested += 1
                                fallback_p_values.append(float(fallback_p))
                                seed_fallback_p_values.append(float(fallback_p))
                                if bool(fallback_result["accepted"]):
                                    fallback_accepted += 1
                                    seed_fallback_accepted += 1
                                    if fallback_full:
                                        fallback_full_recovered += 1
                                        seed_fallback_full_recovered += 1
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
                full_match = family == "true_switch" and _matches_known_true_switch(candidate)
                full_mechanism_match += int(full_match)
                seed_full_match += int(full_match)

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
                    if full_match:
                        full_mechanism_recovered += 1
                        seed_full_recovered += 1

            per_seed.append({
                "seed": seed,
                "tasks_requested": tasks_per_family,
                "candidate_proposed": seed_proposed,
                "discovery_abstained": seed_abstained,
                "discovery_abstention_reasons": seed_abstention_reasons,
                "p_values_tested": seed_tested,
                "p_values_unavailable": seed_unavailable,
                "verifier_accepted": seed_accepted,
                "exact_true_gate_proposed": seed_exact if family == "true_switch" else None,
                "exact_true_gate_accepted": seed_exact_accepted if family == "true_switch" else None,
                "full_mechanism_matches": seed_full_match if family == "true_switch" else None,
                "full_mechanism_recovered_after_verifier": seed_full_recovered if family == "true_switch" else None,
                "selected_feature_counts": {
                    str(f): seed_features.count(f) for f in sorted(set(seed_features))
                },
                "p_value_median": float(np.median(seed_p_values)) if seed_p_values else None,
                "global_ambiguity_fallback": {
                    "attempted": seed_fallback_attempted,
                    "candidate_proposed": seed_fallback_proposed,
                    "p_values_tested": seed_fallback_tested,
                    "p_values_unavailable": seed_fallback_unavailable,
                    "verifier_accepted_at_predeclared_alpha": seed_fallback_accepted,
                    "full_mechanism_matches": seed_fallback_full_matches if family == "true_switch" else None,
                    "full_mechanism_recovered": seed_fallback_full_recovered if family == "true_switch" else None,
                    "terminal_reasons": seed_fallback_reasons,
                    "alpha_sensitivity": [
                        {"alpha": a, "accepted": sum(p < a for p in seed_fallback_p_values)}
                        for a in ALPHA_SENSITIVITY
                    ],
                },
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
            "discovery_abstention_reasons": abstention_reasons,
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
            "full_mechanism_matches": full_mechanism_match if family == "true_switch" else None,
            "full_mechanism_recovered_after_verifier": full_mechanism_recovered if family == "true_switch" else None,
            "full_mechanism_match_rate_among_proposed": (
                full_mechanism_match / proposed if proposed else None
            ) if family == "true_switch" else None,
            "full_mechanism_recovery_rate_among_requested": (
                full_mechanism_recovered / (tasks_per_family * len(seeds))
            ) if family == "true_switch" else None,
            "true_gate_detection_rate_among_exact_proposals": (
                exact_feature_accepted / exact_feature if exact_feature else None
            ) if family == "true_switch" else None,
            "p_value_median": float(np.median(p_values)) if p_values else None,
            "global_ambiguity_fallback": {
                "attempted": fallback_attempted,
                "candidate_proposed": fallback_proposed,
                "p_values_tested": fallback_tested,
                "p_values_unavailable": fallback_unavailable,
                "verifier_accepted_at_predeclared_alpha": fallback_accepted,
                "verifier_acceptance_rate_among_tested": fallback_accepted / fallback_tested if fallback_tested else None,
                "verifier_acceptance_wilson_95_among_tested": _wilson(fallback_accepted, fallback_tested),
                "full_mechanism_matches": fallback_full_matches if family == "true_switch" else None,
                "full_mechanism_recovered": fallback_full_recovered if family == "true_switch" else None,
                "full_mechanism_recovery_rate_among_fallback_attempts": (
                    fallback_full_recovered / fallback_attempted if fallback_attempted else None
                ) if family == "true_switch" else None,
                "terminal_reasons": fallback_reasons,
                "alpha_sensitivity": [
                    {
                        "alpha": a,
                        "accepted": sum(p < a for p in fallback_p_values),
                        "tested": len(fallback_p_values),
                        "acceptance_rate": sum(p < a for p in fallback_p_values) / len(fallback_p_values) if fallback_p_values else None,
                        "wilson_95": _wilson(sum(p < a for p in fallback_p_values), len(fallback_p_values)),
                    }
                    for a in ALPHA_SENSITIVITY
                ],
            },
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
        "full_mechanism_diagnostic": {
            "true_gate_feature": 0,
            "true_threshold": 0.0,
            "threshold_absolute_tolerance": THRESHOLD_ABS_TOLERANCE,
            "lower_support": [1, 3],
            "lower_coefficients": [1.2, 2.0, -0.5],
            "upper_support": [2, 4],
            "upper_coefficients": [-0.7, -1.5, 0.8],
            "coefficient_absolute_tolerance": COEFFICIENT_ABS_TOLERANCE,
            "definition": "Exact gate feature and supports, threshold within fixed absolute tolerance, and every coefficient within fixed absolute tolerance; full recovery additionally requires held-out verifier acceptance.",
        },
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
            "The opt-in ambiguous-global-baseline fallback is exploratory only; it retains the minimum-BIC global support but does not resolve support identifiability. Its results are not used in the strict candidate metrics.",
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
