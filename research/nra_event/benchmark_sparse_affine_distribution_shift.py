"""Evaluate sparse-affine mechanism transfer under covariance shift.

The target mechanism is fixed while a distractor feature's correlation with a
causal feature changes between train and test. This isolates a specific
distribution-shift failure mode; it is not a broad NRA architecture benchmark.
"""
from __future__ import annotations

import argparse
import json
from math import sqrt
from statistics import mean

import numpy as np

from research.nra_event.noisy_sparse_affine_discovery import (
    discover_noisy_sparse_affine_map,
)


TRUE_SUPPORT = (1, 5)


def _features(rng: np.random.Generator, n: int, correlation: float) -> np.ndarray:
    x = rng.normal(size=(n, 7))
    independent = rng.normal(size=n)
    x[:, 6] = correlation * x[:, 1] + np.sqrt(
        max(0.0, 1.0 - correlation**2)
    ) * independent
    return x


def _target(x: np.ndarray, noise: float, rng: np.random.Generator) -> np.ndarray:
    return 0.8 + 1.7 * x[:, 1] - 0.4 * x[:, 5] + rng.normal(
        scale=noise, size=len(x)
    )


def _rmse(prediction: np.ndarray, target: np.ndarray) -> float:
    return float(np.sqrt(np.mean((prediction - target) ** 2)))


def run(
    tasks: int = 100,
    train_examples: int = 180,
    test_examples: int = 1000,
    noise: float = 0.2,
    seed: int = 20261218,
    ambiguity_delta_bic: float = 2.0,
) -> dict:
    if min(tasks, train_examples, test_examples) < 1 or noise < 0:
        raise ValueError("sample counts must be positive and noise nonnegative")

    rng = np.random.default_rng(seed)
    conditions = (
        ("no_shift", 0.0, 0.0, False),
        ("moderate_shift", 0.0, 0.9, False),
        ("correlation_reversal", 0.99, -0.99, False),
        ("near_collinear_train_then_reversal", 0.9999, -0.9999, False),
        # The data distribution is stable, but the target mechanism changes.
        ("target_mechanism_drift", 0.0, 0.0, True),
    )
    rows = []
    for name, train_corr, test_corr, target_drift in conditions:
        accepted = correct_support = 0
        sparse_errors, dense_errors, oracle_errors = [], [], []
        for _ in range(tasks):
            train_x = _features(rng, train_examples, train_corr)
            test_x = _features(rng, test_examples, test_corr)
            train_y = _target(train_x, noise, rng)
            if target_drift:
                test_y = 0.8 - 1.2 * test_x[:, 2] + 0.9 * test_x[:, 5]
            else:
                test_y = 0.8 + 1.7 * test_x[:, 1] - 0.4 * test_x[:, 5]

            examples = [
                (row, (target,)) for row, target in zip(train_x, train_y)
            ]
            sparse = discover_noisy_sparse_affine_map(
                examples, max_features=2, ambiguity_delta_bic=ambiguity_delta_bic
            )
            if sparse is not None:
                accepted += 1
                if sparse.outputs[0].features == TRUE_SUPPORT:
                    correct_support += 1
                sparse_prediction = np.asarray(
                    [sparse.apply(row)[0] for row in test_x]
                )
                sparse_errors.append(_rmse(sparse_prediction, test_y))

            # Dense least squares is a transparent conventional comparator.
            design = np.column_stack((np.ones(train_examples), train_x))
            dense_coefficients, _, _, _ = np.linalg.lstsq(
                design, train_y, rcond=None
            )
            test_design = np.column_stack((np.ones(test_examples), test_x))
            dense_prediction = test_design @ dense_coefficients
            dense_errors.append(_rmse(dense_prediction, test_y))
            test_oracle = (
                0.8 - 1.2 * test_x[:, 2] + 0.9 * test_x[:, 5]
                if target_drift
                else 0.8 + 1.7 * test_x[:, 1] - 0.4 * test_x[:, 5]
            )
            oracle_errors.append(_rmse(test_oracle, test_y))

        rows.append({
            "condition": name,
            "target_mechanism_changed": target_drift,
            "test_target_support": [2, 5] if target_drift else list(TRUE_SUPPORT),
            "train_distractor_correlation": train_corr,
            "test_distractor_correlation": test_corr,
            "tasks": tasks,
            "sparse_acceptances": accepted,
            "sparse_abstentions": tasks - accepted,
            "correct_supports_among_all_tasks": correct_support,
            "wrong_supports_among_acceptances": accepted - correct_support,
            "false_discovery_fraction_among_acceptances": ((accepted - correct_support) / accepted if accepted else None),
            "correct_support_fraction_among_acceptances": (
                correct_support / accepted if accepted else None
            ),
            "sparse_test_rmse_when_accepted_mean": (
                mean(sparse_errors) if sparse_errors else None
            ),
            "dense_least_squares_test_rmse_mean": mean(dense_errors),
            "noise_floor_rmse_mean": mean(oracle_errors),
            "sparse_coverage": accepted / tasks,
        })

    return {
        "seed": seed,
        "train_examples_per_task": train_examples,
        "test_examples_per_task": test_examples,
        "input_dimensions": 7,
        "true_support": list(TRUE_SUPPORT),
        "target_mechanism": "0.8 + 1.7*x[1] - 0.4*x[5]",
        "noise_std": noise,
        "ambiguity_delta_bic": ambiguity_delta_bic,
        "results": rows,
        "limitations": [
            "Synthetic linear systems with controlled covariance and target-mechanism shifts.",
            "The target-mechanism-drift condition intentionally changes the true support after training.",
            "Dense least squares is one comparator, not a complete baseline suite.",
            "No wall-clock, memory, energy, or independent reproduction claim.",
        ],
    }



def _wilson_interval(successes: int, total: int) -> list[float] | None:
    if total == 0:
        return None
    z = 1.959963984540054
    p = successes / total
    denominator = 1.0 + z * z / total
    center = (p + z * z / (2.0 * total)) / denominator
    radius = z * sqrt(
        p * (1.0 - p) / total + z * z / (4.0 * total * total)
    ) / denominator
    return [max(0.0, center - radius), min(1.0, center + radius)]


def run_multiseed(
    seeds: list[int],
    tasks_per_seed: int = 30,
    train_examples: int = 180,
    test_examples: int = 1000,
    noise: float = 0.2,
    ambiguity_delta_bic: float = 2.0,
) -> dict:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be nonempty and unique")
    runs = [
        run(
            tasks=tasks_per_seed,
            train_examples=train_examples,
            test_examples=test_examples,
            noise=noise,
            seed=seed,
            ambiguity_delta_bic=ambiguity_delta_bic,
        )
        for seed in seeds
    ]
    aggregate = []
    for index, name in enumerate(
        ("no_shift", "moderate_shift", "correlation_reversal", "near_collinear_train_then_reversal", "target_mechanism_drift")
    ):
        rows = [result["results"][index] for result in runs]
        total = sum(row["tasks"] for row in rows)
        accepted = sum(row["sparse_acceptances"] for row in rows)
        correct = sum(row["correct_supports_among_all_tasks"] for row in rows)
        wrong = sum(row["wrong_supports_among_acceptances"] for row in rows)
        sparse_weighted = [
            row["sparse_test_rmse_when_accepted_mean"] * row["sparse_acceptances"]
            for row in rows if row["sparse_acceptances"]
        ]
        sparse_n = sum(row["sparse_acceptances"] for row in rows)
        aggregate.append({
            "condition": name,
            "seeds": len(seeds),
            "tasks": total,
            "sparse_acceptances": accepted,
            "sparse_abstentions": total - accepted,
            "correct_supports": correct,
            "wrong_supports_among_acceptances": wrong,
            "support_recovery_rate_all_tasks": correct / total,
            "support_recovery_wilson_95": _wilson_interval(correct, total),
            "correct_support_fraction_among_acceptances": (
                correct / accepted if accepted else None
            ),
            "false_discovery_fraction_among_acceptances": (
                wrong / accepted if accepted else None
            ),
            "sparse_coverage": accepted / total,
            "sparse_test_rmse_weighted_mean": (
                sum(sparse_weighted) / sparse_n if sparse_n else None
            ),
            "dense_least_squares_test_rmse_mean": mean(
                row["dense_least_squares_test_rmse_mean"] for row in rows
            ),
        })
    return {
        "seeds": seeds,
        "tasks_per_seed_per_condition": tasks_per_seed,
        "train_examples_per_task": train_examples,
        "test_examples_per_task": test_examples,
        "noise_std": noise,
        "ambiguity_delta_bic": ambiguity_delta_bic,
        "aggregate_results": aggregate,
        "per_seed_results": runs,
        "limitations": [
            "Synthetic linear systems with controlled covariance and target-mechanism shifts.",
            "The target-mechanism-drift condition changes the true support after training.",
            "Support recovery is evaluated against the training mechanism; test RMSE measures transfer to the changed target.",
            "Dense least squares is one comparator, not a complete baseline suite.",
            "No wall-clock, memory, energy, or independent reproduction claim.",
        ],
    }


def run_threshold_sensitivity(
    seeds: list[int],
    thresholds: list[float],
    tasks_per_seed: int = 30,
    train_examples: int = 180,
    test_examples: int = 1000,
    noise: float = 0.2,
) -> dict:
    if not thresholds or any(value < 0 for value in thresholds):
        raise ValueError("thresholds must be nonempty and nonnegative")
    return {
        "purpose": "Predeclared sensitivity analysis; thresholds are not selected on held-out results.",
        "thresholds": [
            run_multiseed(
                seeds=seeds,
                tasks_per_seed=tasks_per_seed,
                train_examples=train_examples,
                test_examples=test_examples,
                noise=noise,
                ambiguity_delta_bic=threshold,
            )
            for threshold in thresholds
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=100)
    parser.add_argument("--train-examples", type=int, default=180)
    parser.add_argument("--test-examples", type=int, default=1000)
    parser.add_argument("--noise", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=20261218)
    parser.add_argument("--seeds", type=int, nargs="+")
    parser.add_argument("--ambiguity-delta-bic", type=float, default=2.0)
    parser.add_argument("--threshold-sensitivity", type=float, nargs="+")
    args = parser.parse_args()
    if args.threshold_sensitivity:
        if not args.seeds:
            parser.error("--threshold-sensitivity requires --seeds")
        result = run_threshold_sensitivity(
            seeds=args.seeds,
            thresholds=args.threshold_sensitivity,
            tasks_per_seed=args.tasks,
            train_examples=args.train_examples,
            test_examples=args.test_examples,
            noise=args.noise,
        )
    elif args.seeds:
        result = run_multiseed(
            seeds=args.seeds,
            tasks_per_seed=args.tasks,
            train_examples=args.train_examples,
            test_examples=args.test_examples,
            noise=args.noise,
            ambiguity_delta_bic=args.ambiguity_delta_bic,
        )
    else:
        result = run(
            tasks=args.tasks,
            train_examples=args.train_examples,
            test_examples=args.test_examples,
            noise=args.noise,
            seed=args.seed,
            ambiguity_delta_bic=args.ambiguity_delta_bic,
        )
    print(json.dumps(result, indent=2))
