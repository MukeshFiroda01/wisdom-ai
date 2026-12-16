"""Measure how independent validation size affects false regime discovery.

The candidate and global sparse-affine baseline are fitted once on an independent
training split. Validation sizes are varied using fresh samples. In particular,
a context-dependent noise scale with a single conditional mean is a negative
control: increasing validation size should reduce spurious acceptance if the
validation statistic is well calibrated.
"""
from __future__ import annotations

import argparse
import json
from math import sqrt
from statistics import mean
from typing import Sequence

import numpy as np

from research.nra_event.benchmark_contextual_validation import _make_task, _validation_gate
from research.nra_event.contextual_sparse_affine import (
    discover_contextual_sparse_affine_map,
)
from research.nra_event.noisy_sparse_affine_discovery import (
    discover_noisy_sparse_affine_map,
)


def _wilson(successes: int, total: int, z: float = 1.959963984540054) -> list[float] | None:
    if total <= 0:
        return None
    p = successes / total
    denominator = 1.0 + z * z / total
    center = (p + z * z / (2.0 * total)) / denominator
    margin = z * sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total)) / denominator
    return [max(0.0, center - margin), min(1.0, center + margin)]


def run(
    tasks: int = 25,
    validation_sizes: Sequence[int] = (250, 1000, 4000),
    seed: int = 20261221,
) -> dict:
    if tasks < 1 or not validation_sizes or any(size < 2 for size in validation_sizes):
        raise ValueError("tasks must be positive and validation sizes must be at least two")
    sizes = tuple(sorted(set(int(size) for size in validation_sizes)))
    rng = np.random.default_rng(seed)
    output = []

    for family in ("true_switch", "variance_only"):
        counters = {
            size: {"proposed": 0, "accepted": 0, "gains": []}
            for size in sizes
        }
        abstained = 0
        correct_gate = 0

        for _ in range(tasks):
            x_train, _, y_train = _make_task(rng, family, 350, 0.04)
            training = [(row, (target,)) for row, target in zip(x_train, y_train)]
            candidate = discover_contextual_sparse_affine_map(
                training, max_features=2, minimum_improvement_bic=6.0
            )
            global_model = discover_noisy_sparse_affine_map(training, max_features=2)
            if candidate is None or global_model is None:
                abstained += 1
                continue
            if family == "true_switch" and candidate.context_feature == 0:
                correct_gate += 1

            for size in sizes:
                x_val, _, y_val = _make_task(rng, family, size, 0.04)
                accepted, gain, lower = _validation_gate(
                    global_model, candidate, x_val, y_val
                )
                row = counters[size]
                row["proposed"] += 1
                row["accepted"] += int(accepted)
                row["gains"].append({"mean_gain": gain, "lower_95": lower})

        size_results = []
        for size in sizes:
            row = counters[size]
            proposed = row["proposed"]
            accepted = row["accepted"]
            gains = row["gains"]
            size_results.append({
                "validation_examples": size,
                "candidate_proposed": proposed,
                "validation_accepted": accepted,
                "acceptance_rate_among_proposed": accepted / proposed if proposed else None,
                "acceptance_rate_wilson_95": _wilson(accepted, proposed),
                "mean_paired_absolute_gain": (
                    mean(item["mean_gain"] for item in gains) if gains else None
                ),
                "mean_lower_95_bound": (
                    mean(item["lower_95"] for item in gains) if gains else None
                ),
            })

        output.append({
            "family": family,
            "true_hard_mean_switch": family == "true_switch",
            "tasks": tasks,
            "discovery_abstained": abstained,
            "correct_context_feature_among_proposed": (
                correct_gate if family == "true_switch" else None
            ),
            "validation_size_results": size_results,
        })

    return {
        "seed": seed,
        "training_examples_per_task": 350,
        "validation_sizes": list(sizes),
        "validation_samples_are_fresh_per_size": True,
        "validation_rule": (
            "Accept only when the one-sided normal 95% lower bound on paired "
            "absolute-error improvement over the global model is positive."
        ),
        "results": output,
        "limitations": [
            "Synthetic one-threshold sparse-affine tasks only.",
            "The candidate hypothesis is selected on training data and is not refit per validation size.",
            "The paired normal interval may be miscalibrated under heavy-tailed or strongly heteroscedastic loss differences.",
            "Finite task counts; Wilson intervals quantify only these sampled task families.",
            "No physical sensor, compute-energy, hardware, or transformer comparison.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=25)
    parser.add_argument("--validation-sizes", type=int, nargs="+", default=[250, 1000, 4000])
    parser.add_argument("--seed", type=int, default=20261221)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.validation_sizes, args.seed), indent=2))


if __name__ == "__main__":
    main()
