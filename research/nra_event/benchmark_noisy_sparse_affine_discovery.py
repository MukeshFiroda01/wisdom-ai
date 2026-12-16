"""Stress-test noisy sparse discovery across noise and feature correlation."""
from __future__ import annotations

import argparse
import json
from statistics import mean

import numpy as np

from research.nra_event.noisy_sparse_affine_discovery import (
    discover_noisy_sparse_affine_map,
)


def run(tasks: int = 100, seed: int = 20261217) -> dict:
    rng = np.random.default_rng(seed)
    records = []
    for correlation in (0.0, 0.9, 0.99):
        for noise_scale in (0.01, 0.05, 0.2, 0.5):
            recovered = 0
            abstained = 0
            sparse_errors = []
            dense_errors = []
            for _ in range(tasks):
                train_x = rng.normal(size=(240, 8))
                test_x = rng.normal(size=(100, 8))
                for matrix in (train_x, test_x):
                    independent = rng.normal(size=len(matrix))
                    matrix[:, 5] = (
                        correlation * matrix[:, 1]
                        + np.sqrt(1.0 - correlation**2) * independent
                    )

                weights = np.zeros(8)
                weights[1], weights[4] = 2.0, -0.7
                bias = 1.5
                train_y = bias + train_x @ weights
                test_y = bias + test_x @ weights
                train_y += rng.normal(scale=noise_scale, size=len(train_y))

                examples = [
                    (row, (target,)) for row, target in zip(train_x, train_y)
                ]
                model = discover_noisy_sparse_affine_map(
                    examples, max_features=3, ambiguity_delta_bic=2.0
                )
                if model is None:
                    abstained += 1
                    sparse_errors.append(float("nan"))
                else:
                    if model.outputs[0].features == (1, 4):
                        recovered += 1
                    predictions = np.asarray(
                        [model.apply(row)[0] for row in test_x]
                    )
                    sparse_errors.append(float(np.sqrt(np.mean((predictions-test_y)**2))))

                dense_design = np.column_stack((np.ones(len(train_x)), train_x))
                dense_coefficients, *_ = np.linalg.lstsq(
                    dense_design, train_y, rcond=None
                )
                dense_prediction = (
                    np.column_stack((np.ones(len(test_x)), test_x))
                    @ dense_coefficients
                )
                dense_errors.append(
                    float(np.sqrt(np.mean((dense_prediction-test_y)**2)))
                )

            valid_sparse = [value for value in sparse_errors if np.isfinite(value)]
            records.append({
                "feature_correlation": correlation,
                "noise_std": noise_scale,
                "tasks": tasks,
                "support_recovery": recovered,
                "abstentions": abstained,
                "mean_sparse_test_rmse_when_fitted": (
                    mean(valid_sparse) if valid_sparse else None
                ),
                "mean_dense_test_rmse": mean(dense_errors),
            })
    return {
        "seed": seed,
        "input_dimensions": 8,
        "true_support": [1, 4],
        "training_examples_per_task": 240,
        "heldout_examples_per_task": 100,
        "results": records,
        "limitations": [
            "Synthetic linear systems with Gaussian noise only.",
            "Feature correlation is controlled only for one distractor feature.",
            "BIC subset selection is exhaustive only up to three active features.",
            "No wall-clock, memory-bandwidth, or energy comparison is claimed.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261217)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.seed), indent=2))
