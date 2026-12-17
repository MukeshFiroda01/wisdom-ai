"""Stress contextual sparse-affine discovery under heavy tails and correlated contexts."""
from __future__ import annotations

import argparse
import json

import numpy as np

from research.nra_event.contextual_sparse_affine import discover_contextual_sparse_affine_map
from research.nra_event.noisy_sparse_affine_discovery import discover_noisy_sparse_affine_map


def _sample(rng: np.random.Generator, family: str, n: int, noise: float):
    z = rng.normal(size=(n, 6))
    z[:, 5] = 0.85 * z[:, 0] + np.sqrt(1.0 - 0.85**2) * z[:, 5]
    lower = 1.2 + 2.0 * z[:, 1] - 0.5 * z[:, 3]
    upper = -0.7 - 1.5 * z[:, 2] + 0.8 * z[:, 4]
    if family == "true_switch":
        mean = np.where(z[:, 0] <= 0.0, lower, upper)
        scale = np.full(n, noise)
    elif family == "variance_only":
        mean = lower
        scale = np.where(z[:, 0] <= 0.0, noise, noise * 8.0)
    elif family == "variance_distinct_correlated":
        mean = lower
        scale = np.where(z[:, 5] <= 0.0, noise, noise * 8.0)
    else:
        raise ValueError(f"unknown family: {family}")
    observed = mean + noise * np.where(scale > noise, 8.0, 1.0) * (
        rng.standard_t(df=3, size=n) / np.sqrt(3.0)
    )
    return z, mean, observed


def _predict(model, x: np.ndarray) -> np.ndarray:
    return np.asarray([model.apply(row)[0] for row in x], dtype=float)


def run(tasks: int = 12, train_size: int = 500, test_size: int = 2000,
        noise: float = 0.04, seed: int = 20261224) -> dict:
    if tasks < 2 or train_size < 60 or test_size < 2 or noise <= 0:
        raise ValueError("need >=2 tasks, >=60 training rows, >=2 test rows, and positive noise")
    rng = np.random.default_rng(seed)
    results = []
    for family in ("true_switch", "variance_only", "variance_distinct_correlated"):
        gains, selected, accepted, positive, correct_gate = [], [], 0, 0, 0
        for _ in range(tasks):
            xt, _, yt = _sample(rng, family, train_size, noise)
            xs, clean, _ = _sample(rng, family, test_size, noise)
            examples = [(row, (float(y),)) for row, y in zip(xt, yt)]
            global_model = discover_noisy_sparse_affine_map(examples, max_features=2)
            contextual = discover_contextual_sparse_affine_map(
                examples, max_features=2, minimum_improvement_bic=6.0
            )
            if global_model is None or contextual is None:
                continue
            accepted += 1
            selected.append(int(contextual.context_feature))
            if family == "true_switch" and contextual.context_feature == 0:
                correct_gate += 1
            gain = float(np.mean(np.abs(_predict(global_model, xs) - clean)) -
                         np.mean(np.abs(_predict(contextual, xs) - clean)))
            gains.append(gain)
            positive += int(gain > 0)
        negative_control = family != "true_switch"
        results.append({
            "family": family,
            "tasks_requested": tasks,
            "tasks_accepted": accepted,
            "tasks_abstained": tasks - accepted,
            "contextual_acceptance_rate": accepted / tasks,
            "accepted_tasks_with_positive_clean_mae_gain": positive,
            "positive_clean_mae_gain_rate": positive / accepted if accepted else None,
            "mean_clean_mae_gain": float(np.mean(gains)) if gains else None,
            "true_mean_gate_selected_feature_0": correct_gate if family == "true_switch" else None,
            "selected_context_features": selected,
            "selected_context_feature_counts": {
                str(feature): selected.count(feature) for feature in sorted(set(selected))
            },
            "negative_control_false_context_acceptances": accepted if negative_control else None,
            "negative_control_false_context_acceptance_rate": (
                accepted / tasks if negative_control else None
            ),
        })
    return {
        "seed": seed, "train_size": train_size, "test_size": test_size,
        "noise": noise, "noise_distribution": "standardized Student-t, df=3",
        "correlated_context_features": [0, 5], "correlation": 0.85,
        "mean_switch_feature": 0, "variance_distinct_feature": 5,
        "results": results,
        "limitations": [
            "Synthetic six-dimensional sparse-affine tasks only.",
            "Heavy-tailed noise and one correlated context pair; not broad robustness.",
            "Clean-MAE gains are conditional on both models being accepted.",
            "Contextual acceptance on variance-only controls is a false mean-regime discovery.",
            "No calibrated likelihood, hardware, energy, or transformer comparison.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=12)
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--test-size", type=int, default=2000)
    parser.add_argument("--noise", type=float, default=0.04)
    parser.add_argument("--seed", type=int, default=20261224)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.train_size, args.test_size, args.noise, args.seed), indent=2))
