"""Benchmark exact hybrid affine discovery on synthetic interacting variables."""
from __future__ import annotations

import argparse
import json
import random
from fractions import Fraction
from statistics import median

from research.nra_event.hybrid_primitives import discover_hybrid_affine_primitive


def _score(predictions, expected):
    errors = [abs(float(a - b)) for a, b in zip(predictions, expected)]
    return {
        "exact_rate": sum(a == b for a, b in zip(predictions, expected)) / max(len(expected), 1),
        "mae": sum(errors) / max(len(errors), 1),
    }


def run(tasks: int = 100, seed: int = 20261220) -> dict:
    if tasks < 1:
        raise ValueError("tasks must be positive")
    rng = random.Random(seed)
    exact_rates = []
    maes = []
    recovered = 0
    for _ in range(tasks):
        feature = rng.randrange(3)
        threshold = rng.randrange(-2, 3)
        lower = [rng.choice([-3, -2, -1, 1, 2, 3]) for _ in range(3)]
        upper = [rng.choice([-3, -2, -1, 1, 2, 3]) for _ in range(3)]
        lower_b, upper_b = rng.randrange(-5, 6), rng.randrange(-5, 6)
        if lower == upper and lower_b == upper_b:
            upper_b += 1

        def target(x):
            weights, bias = (lower, lower_b) if x[feature] <= threshold else (upper, upper_b)
            return bias + sum(a * b for a, b in zip(weights, x))

        candidates = [
            (x, target(x))
            for x in __import__("itertools").product(range(-4, 5), repeat=3)
        ]
        rng.shuffle(candidates)
        train = candidates[:180]
        heldout = candidates[180:]
        model = discover_hybrid_affine_primitive(train)
        if model is None:
            continue
        recovered += 1
        predictions = [model.apply(x) for x, _ in heldout]
        score = _score(predictions, [y for _, y in heldout])
        exact_rates.append(score["exact_rate"])
        maes.append(score["mae"])

    return {
        "configuration": {"requested_tasks": tasks, "seed": seed, "dimensions": 3},
        "recovered_tasks": recovered,
        "recovery_rate": recovered / tasks,
        "median_heldout_exact_rate": median(exact_rates) if exact_rates else None,
        "median_heldout_mae": median(maes) if maes else None,
        "scope": "noiseless three-variable, one-axis-threshold, two-regime affine systems",
        "limitations": [
            "Synthetic exact arithmetic; no observation noise or missing features.",
            "One threshold and one scalar output only.",
            "The learner is given the hypothesis family; this is not open-ended rule discovery.",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261220)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.seed), indent=2))


if __name__ == "__main__":
    main()
