"""Held-out validation for context-gated sparse-affine discovery.

Predictive-loss acceptance and conditional-mean verification are reported as
separate decisions. Candidate feature and threshold selection happen on the
training split; both diagnostics use an independent validation split.
"""
from __future__ import annotations

import argparse
import json
from math import sqrt
from statistics import mean

import numpy as np

from research.nra_event.contextual_mean_verification import (
    verify_contextual_mean_change,
)
from research.nra_event.contextual_sparse_affine import (
    discover_contextual_sparse_affine_map,
)
from research.nra_event.noisy_sparse_affine_discovery import (
    discover_noisy_sparse_affine_map,
)


def _wilson(successes: int, total: int, z: float = 1.96) -> list[float] | None:
    if total == 0:
        return None
    p = successes / total
    denom = 1.0 + z * z / total
    center = (p + z * z / (2 * total)) / denom
    radius = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return [max(0.0, center - radius), min(1.0, center + radius)]


def _validation_gate(global_model, candidate, x_val, y_val) -> tuple[bool, float, float]:
    base = np.asarray([global_model.apply(row)[0] for row in x_val])
    proposed = np.asarray([candidate.apply(row)[0] for row in x_val])
    paired_gain = np.abs(y_val - base) - np.abs(y_val - proposed)
    gain = float(np.mean(paired_gain))
    standard_error = float(np.std(paired_gain, ddof=1) / sqrt(len(paired_gain)))
    lower_95 = gain - 1.96 * standard_error
    return lower_95 > 0.0, gain, lower_95


def _make_task(rng: np.random.Generator, family: str, n: int, noise: float):
    x = rng.normal(size=(n, 5))
    if family == "true_switch":
        mean_y = np.where(
            x[:, 0] <= 0,
            1.2 + 2.0 * x[:, 1] - 0.5 * x[:, 3],
            -0.7 - 1.5 * x[:, 2] + 0.8 * x[:, 4],
        )
        observed = mean_y + rng.normal(scale=noise, size=n)
    elif family == "variance_only":
        mean_y = 1.2 + 2.0 * x[:, 1] - 0.5 * x[:, 3]
        scale = np.where(x[:, 0] <= 0, noise, max(noise * 12.0, 0.25))
        observed = mean_y + rng.normal(scale=scale, size=n)
    else:
        raise ValueError(f"unknown family: {family}")
    return x, mean_y, observed


def run(tasks: int = 20, seed: int = 20261217) -> dict:
    if tasks < 1:
        raise ValueError("tasks must be positive")
    rng = np.random.default_rng(seed)
    results = []
    for family in ("true_switch", "variance_only"):
        proposed = validated = abstained = 0
        correct_gate = mean_verified = 0
        validation_gains = []
        mean_verification = []
        test_candidate_errors = []
        test_global_errors = []
        for _ in range(tasks):
            x, clean, observed = _make_task(rng, family, 1000, 0.04)
            train = [(a, (b,)) for a, b in zip(x[:350], observed[:350])]
            validation_x, validation_y = x[350:600], observed[350:600]
            test_x, test_clean = x[600:], clean[600:]

            candidate = discover_contextual_sparse_affine_map(
                train, max_features=2, minimum_improvement_bic=6.0
            )
            global_model = discover_noisy_sparse_affine_map(
                train, max_features=2
            )
            if candidate is None or global_model is None:
                abstained += 1
                continue
            proposed += 1
            if family == "true_switch" and candidate.context_feature == 0:
                correct_gate += 1

            mean_result = verify_contextual_mean_change(
                global_model, candidate, validation_x, validation_y
            )
            mean_verification.append(mean_result)
            mean_verified += int(mean_result["accepted"])

            accepted, gain, lower = _validation_gate(
                global_model, candidate, validation_x, validation_y
            )
            validation_gains.append({"mean_absolute_gain": gain, "lower_95": lower})
            if not accepted:
                continue
            validated += 1
            candidate_pred = np.asarray([candidate.apply(row)[0] for row in test_x])
            global_pred = np.asarray([global_model.apply(row)[0] for row in test_x])
            test_candidate_errors.extend(np.abs(candidate_pred - test_clean).tolist())
            test_global_errors.extend(np.abs(global_pred - test_clean).tolist())

        results.append({
            "family": family,
            "tasks": tasks,
            "candidate_proposed": proposed,
            "validation_accepted_for_prediction": validated,
            "validation_rejected_for_prediction": proposed - validated,
            "discovery_abstained": abstained,
            "prediction_validation_acceptance_rate": validated / tasks,
            "prediction_validation_acceptance_wilson_95": _wilson(validated, tasks),
            "mean_change_verified": mean_verified,
            "mean_change_verification_rate_among_proposed": (
                mean_verified / proposed if proposed else None
            ),
            "mean_change_verification_wilson_95": _wilson(mean_verified, proposed),
            "mean_verification_details": mean_verification,
            "correct_context_feature_among_proposed": (
                correct_gate if family == "true_switch" else None
            ),
            "mean_validation_absolute_gain_when_proposed": (
                mean(row["mean_absolute_gain"] for row in validation_gains)
                if validation_gains else None
            ),
            "mean_test_absolute_error_candidate": (
                mean(test_candidate_errors) if test_candidate_errors else None
            ),
            "mean_test_absolute_error_global": (
                mean(test_global_errors) if test_global_errors else None
            ),
            "test_evaluated_only_after_prediction_validation_acceptance": True,
        })
    return {
        "seed": seed,
        "train_examples": 350,
        "validation_examples": 250,
        "test_examples": 400,
        "noise_base_std": 0.04,
        "mean_verification_rule": (
            "Two-sided Welch-style test of global-model residual means across "
            "the preselected context split, with separate region variances and "
            "a normal-reference p-value at alpha=0.05."
        ),
        "prediction_validation_rule": (
            "Accept prediction candidate only when the one-sided normal 95% "
            "lower bound on paired absolute-error improvement is positive."
        ),
        "limitations": [
            "Synthetic observed-context systems; two regimes and one threshold.",
            "Mean verifier is an approximate parametric test, not distribution-free.",
            "The discovery procedure still assumes sparse affine local models.",
            "A small task count gives wide uncertainty; this is a stress test, not proof.",
            "No energy, hardware, transformer, or general-intelligence comparison.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=20)
    parser.add_argument("--seed", type=int, default=20261217)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.seed), indent=2))
