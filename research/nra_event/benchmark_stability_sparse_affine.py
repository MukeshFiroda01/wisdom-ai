"""Compare plain BIC acceptance with bootstrap support stability.

Reports correctness, coverage, and false acceptance separately. This is a
synthetic linear-system diagnostic, not evidence of causal identification.
"""
from __future__ import annotations

import argparse
import json
from time import perf_counter

import numpy as np

from research.nra_event.noisy_sparse_affine_discovery import (
    discover_noisy_sparse_affine_map,
)
from research.nra_event.stability_sparse_affine import (
    discover_stable_noisy_sparse_affine_map,
)


def _wilson_interval(successes: int, trials: int, z: float = 1.96):
    if trials == 0:
        return None
    p = successes / trials
    denominator = 1.0 + z * z / trials
    center = (p + z * z / (2.0 * trials)) / denominator
    radius = z * np.sqrt(
        p * (1.0 - p) / trials + z * z / (4.0 * trials * trials)
    ) / denominator
    return [float(max(0.0, center - radius)), float(min(1.0, center + radius))]


def _metrics(accepted: int, correct: int, tasks: int) -> dict:
    wrong = accepted - correct
    return {
        "tasks": tasks,
        "accepted": accepted,
        "correct_accepted": correct,
        "wrong_accepted": wrong,
        "abstentions": tasks - accepted,
        "coverage": accepted / tasks if tasks else None,
        "selective_accuracy": correct / accepted if accepted else None,
        "false_acceptance_rate_all_tasks": wrong / tasks if tasks else None,
        "false_discovery_fraction_among_accepts": wrong / accepted if accepted else None,
        "correct_discovery_rate_all_tasks": correct / tasks if tasks else None,
        "correct_acceptance_wilson_95": _wilson_interval(correct, accepted),
        "wrong_acceptance_wilson_95": _wilson_interval(wrong, tasks),
    }


def run(tasks: int = 20, bootstraps: int = 20, seed: int = 20261217) -> dict:
    if tasks < 1 or bootstraps < 1:
        raise ValueError("tasks and bootstraps must both be positive")

    rng = np.random.default_rng(seed)
    results = []
    for correlation in (0.0, 0.9, 0.99):
        for noise in (0.02, 0.2):
            bic_accepted = bic_correct = 0
            stable_accepted = stable_correct = 0
            stability_scores = []
            bic_seconds = stability_seconds = 0.0

            for _ in range(tasks):
                x = rng.normal(size=(180, 7))
                distractor = rng.normal(size=len(x))
                x[:, 6] = (
                    correlation * x[:, 1]
                    + np.sqrt(1.0 - correlation**2) * distractor
                )
                y = 0.8 + 1.7 * x[:, 1] - 0.4 * x[:, 5]
                y += rng.normal(scale=noise, size=len(y))
                examples = [
                    (row, (target,)) for row, target in zip(x, y)
                ]

                start = perf_counter()
                plain = discover_noisy_sparse_affine_map(
                    examples, max_features=2
                )
                bic_seconds += perf_counter() - start
                if plain is not None:
                    bic_accepted += 1
                    if plain.outputs[0].features == (1, 5):
                        bic_correct += 1

                start = perf_counter()
                stable = discover_stable_noisy_sparse_affine_map(
                    examples,
                    max_features=2,
                    bootstrap_replicates=bootstraps,
                    minimum_frequency=0.8,
                    seed=int(rng.integers(0, 2**31 - 1)),
                )
                stability_seconds += perf_counter() - start
                if stable.support_frequencies:
                    stability_scores.append(
                        stable.support_frequencies[0][1]
                    )
                if stable.accepted and stable.model is not None:
                    stable_accepted += 1
                    if stable.model.outputs[0].features == (1, 5):
                        stable_correct += 1

            results.append({
                "correlation": correlation,
                "noise_std": noise,
                "plain_bic": _metrics(bic_accepted, bic_correct, tasks),
                "bootstrap_stability": _metrics(
                    stable_accepted, stable_correct, tasks
                ),
                "mean_selected_support_frequency": (
                    float(np.mean(stability_scores))
                    if stability_scores else None
                ),
                "elapsed_seconds": {
                    "plain_bic": bic_seconds,
                    "bootstrap_stability": stability_seconds,
                    "stability_over_bic_ratio": (
                        stability_seconds / bic_seconds
                        if bic_seconds > 0 else None
                    ),
                },
            })

    return {
        "seed": seed,
        "bootstrap_replicates": bootstraps,
        "minimum_frequency": 0.8,
        "results": results,
        "interpretation_guardrail": (
            "Synthetic linear systems only. Report correctness, coverage, "
            "wrong accepted supports, uncertainty, and runtime together. "
            "Bootstrap support stability is not causal identification and "
            "does not establish general NRA superiority."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=20)
    parser.add_argument("--bootstraps", type=int, default=20)
    parser.add_argument("--seed", type=int, default=20261217)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.bootstraps, args.seed), indent=2))
