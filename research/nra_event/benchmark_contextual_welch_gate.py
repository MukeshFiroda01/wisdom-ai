"""Compare predictive-loss validation with independent residual-mean verification.

Candidate feature/threshold and both mean models are selected on training
samples only. A fresh validation sample is used for both gates, and a separate
clean-target test sample measures mechanism recovery after the decision.
"""
from __future__ import annotations

import argparse
import json
from math import sqrt

import numpy as np

from research.nra_event.benchmark_contextual_validation import (
    _make_task,
    _validation_gate,
)
from research.nra_event.contextual_mean_verification import (
    verify_contextual_mean_change,
)
from research.nra_event.contextual_sparse_affine import (
    discover_contextual_sparse_affine_map,
)
from research.nra_event.noisy_sparse_affine_discovery import (
    discover_noisy_sparse_affine_map,
)


def _wilson(successes: int, total: int, z: float = 1.959963984540054) -> list[float] | None:
    if total <= 0:
        return None
    rate = successes / total
    denominator = 1.0 + z * z / total
    center = (rate + z * z / (2.0 * total)) / denominator
    margin = z * sqrt(
        rate * (1.0 - rate) / total + z * z / (4.0 * total * total)
    ) / denominator
    return [max(0.0, center - margin), min(1.0, center + margin)]


def _predict(model, x: np.ndarray) -> np.ndarray:
    return np.asarray([model.apply(row)[0] for row in x], dtype=float)


def run(tasks_per_family: int = 100, seeds: int = 5,
        train_size: int = 350, validation_size: int = 1000,
        test_size: int = 1000) -> dict:
    if tasks_per_family < 1 or seeds < 1 or min(train_size, validation_size, test_size) < 2:
        raise ValueError("task/seed counts and sample sizes must be positive")
    results = []
    for family in ("true_switch", "variance_only"):
        proposed = abstained = old_accepted = welch_accepted = 0
        correct_gate = 0
        old_test_gains = []
        welch_test_gains = []
        all_candidate_test_gains = []
        per_seed = []
        for seed_index in range(seeds):
            seed = 20261218 + seed_index
            rng = np.random.default_rng(seed)
            seed_proposed = seed_old = seed_welch = seed_abstained = 0
            for _ in range(tasks_per_family):
                x_train, _, y_train = _make_task(rng, family, train_size, 0.04)
                x_val, _, y_val = _make_task(rng, family, validation_size, 0.04)
                x_test, clean_test, _ = _make_task(rng, family, test_size, 0.04)
                pairs = [(row, (float(value),)) for row, value in zip(x_train, y_train)]
                candidate = discover_contextual_sparse_affine_map(
                    pairs, max_features=2, minimum_improvement_bic=6.0
                )
                global_model = discover_noisy_sparse_affine_map(pairs, max_features=2)
                if candidate is None or global_model is None:
                    abstained += 1
                    seed_abstained += 1
                    continue

                proposed += 1
                seed_proposed += 1
                if family == "true_switch" and candidate.context_feature == 0:
                    correct_gate += 1
                old_accept, _, _ = _validation_gate(
                    global_model, candidate, x_val, y_val
                )
                new_result = verify_contextual_mean_change(
                    global_model, candidate, x_val, y_val,
                    alpha=0.05, minimum_region_samples=20,
                )
                new_accept = bool(new_result["accepted"])
                old_accepted += int(old_accept)
                welch_accepted += int(new_accept)
                seed_old += int(old_accept)
                seed_welch += int(new_accept)

                base_error = float(np.mean(np.abs(_predict(global_model, x_test) - clean_test)))
                candidate_error = float(np.mean(np.abs(_predict(candidate, x_test) - clean_test)))
                gain = base_error - candidate_error
                all_candidate_test_gains.append(gain)
                if old_accept:
                    old_test_gains.append(gain)
                if new_accept:
                    welch_test_gains.append(gain)

            per_seed.append({
                "seed": seed,
                "candidate_proposed": seed_proposed,
                "discovery_abstained": seed_abstained,
                "old_predictive_loss_gate_accepted": seed_old,
                "welch_residual_mean_gate_accepted": seed_welch,
            })

        results.append({
            "family": family,
            "true_mean_switch": family == "true_switch",
            "tasks_requested": tasks_per_family * seeds,
            "candidate_proposed": proposed,
            "discovery_abstained": abstained,
            "old_predictive_loss_gate_accepted": old_accepted,
            "old_gate_acceptance_rate_among_proposed": old_accepted / proposed if proposed else None,
            "old_gate_acceptance_wilson_95": _wilson(old_accepted, proposed),
            "welch_residual_mean_gate_accepted": welch_accepted,
            "welch_gate_acceptance_rate_among_proposed": welch_accepted / proposed if proposed else None,
            "welch_gate_acceptance_wilson_95": _wilson(welch_accepted, proposed),
            "correct_context_feature_0_among_proposed": (
                correct_gate if family == "true_switch" else None
            ),
            "mean_clean_test_mae_gain_all_proposed": (
                float(np.mean(all_candidate_test_gains)) if all_candidate_test_gains else None
            ),
            "mean_clean_test_mae_gain_after_old_gate": (
                float(np.mean(old_test_gains)) if old_test_gains else None
            ),
            "mean_clean_test_mae_gain_after_welch_gate": (
                float(np.mean(welch_test_gains)) if welch_test_gains else None
            ),
            "per_seed": per_seed,
        })
    return {
        "seeds": seeds,
        "tasks_per_family_per_seed": tasks_per_family,
        "train_size": train_size,
        "validation_size": validation_size,
        "test_size": test_size,
        "validation_rule_old": "One-sided normal 95% lower bound on paired absolute-error gain > 0.",
        "validation_rule_new": "Two-sided Welch t test of held-out global-model residual mean difference across training-selected candidate regions; alpha=0.05.",
        "selection_boundary": "Candidate and global models are fit on training data only; validation is independent; test clean targets are used only after acceptance.",
        "results": results,
        "limitations": [
            "Synthetic sparse-affine true-switch and variance-only families only.",
            "One candidate split is tested per task; this does not validate workflows that test multiple candidates on the same validation set.",
            "Welch t calibration is not distribution-free; severe dependence, extreme tails, or tiny regions can invalidate approximation.",
            "Task-level Wilson intervals quantify these sampled families only.",
            "Clean-test MAE is a mechanism-recovery diagnostic, not observed noisy predictive loss.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks-per-family", type=int, default=100)
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--train-size", type=int, default=350)
    parser.add_argument("--validation-size", type=int, default=1000)
    parser.add_argument("--test-size", type=int, default=1000)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks_per_family, args.seeds, args.train_size,
                         args.validation_size, args.test_size), indent=2))
