"""Stress-test context-dependent sparse affine mechanism discovery."""
from __future__ import annotations

import argparse
import json
from statistics import mean

import numpy as np

from research.nra_event.contextual_sparse_affine import (
    discover_contextual_sparse_affine_map,
)
from research.nra_event.noisy_sparse_affine_discovery import (
    discover_noisy_sparse_affine_map,
)


def run(tasks: int = 30, seed: int = 20261217) -> dict:
    rng = np.random.default_rng(seed)
    rows = []
    for noise in (0.01, 0.05, 0.2):
        accepted = correct_gate = correct_regimes = abstained = 0
        contextual_errors, global_errors = [], []
        for _ in range(tasks):
            x = rng.normal(size=(500, 5))
            lower_y = 1.2 + 2.0*x[:, 1] - 0.5*x[:, 3]
            upper_y = -0.7 - 1.5*x[:, 2] + 0.8*x[:, 4]
            clean = np.where(x[:, 0] <= 0, lower_y, upper_y)
            y = clean + rng.normal(scale=noise, size=len(x))
            examples = [(row, (target,)) for row, target in zip(x, y)]
            split = 350
            model = discover_contextual_sparse_affine_map(
                examples[:split], max_features=2,
                minimum_improvement_bic=6.0,
            )
            global_model = discover_noisy_sparse_affine_map(
                examples[:split], max_features=2
            )
            test_x, test_y = x[split:], clean[split:]
            if model is None:
                abstained += 1
            else:
                accepted += 1
                if model.context_feature == 0:
                    correct_gate += 1
                supports = {
                    model.lower.outputs[0].features,
                    model.upper.outputs[0].features,
                }
                if supports == {(1, 3), (2, 4)}:
                    correct_regimes += 1
                contextual_errors.extend(
                    (model.apply(row)[0] - target)**2
                    for row, target in zip(test_x, test_y)
                )
            if global_model is not None:
                global_errors.extend(
                    (global_model.apply(row)[0] - target)**2
                    for row, target in zip(test_x, test_y)
                )
        rows.append({
            "noise_std": noise,
            "tasks": tasks,
            "accepted": accepted,
            "abstained": abstained,
            "correct_gate_when_accepted": correct_gate,
            "correct_pair_of_regime_supports_when_accepted": correct_regimes,
            "contextual_rmse_when_accepted": (
                float(np.sqrt(mean(contextual_errors))) if contextual_errors else None
            ),
            "global_sparse_rmse_when_accepted": (
                float(np.sqrt(mean(global_errors))) if global_errors else None
            ),
        })
    return {
        "seed": seed,
        "train_examples": 350,
        "heldout_examples": 150,
        "input_dimensions": 5,
        "true_gate_feature": 0,
        "true_regime_supports": [[1, 3], [2, 4]],
        "results": rows,
        "limitations": [
            "Synthetic one-threshold, two-regime affine systems only.",
            "The context feature is observed and the gating family is specified.",
            "No runtime, memory, energy, or general-intelligence claim.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=30)
    parser.add_argument("--seed", type=int, default=20261217)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.seed), indent=2))
