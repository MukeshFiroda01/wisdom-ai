"""Compare symbolic piecewise-rule induction with simple numeric baselines.

Synthetic tasks contain two affine regimes separated by an unknown threshold.
Training uses sparse integer samples; evaluation uses unseen integer and
fractional inputs. This measures a narrow hypothesis family, not intelligence.
"""
from __future__ import annotations

import argparse
import json
import random
from fractions import Fraction
from statistics import median

from research.nra_event.behavioral_primitives import (
    discover_affine_primitive,
    discover_piecewise_affine_primitive,
)


def _truth(x: Fraction, threshold: Fraction, left, right) -> Fraction:
    slope, intercept = left if x <= threshold else right
    return slope * x + intercept


def _metrics(predictions, expected):
    errors = [abs(float(a - b)) for a, b in zip(predictions, expected)]
    return {
        "exact_rate": sum(a == b for a, b in zip(predictions, expected)) / max(len(expected), 1),
        "mean_absolute_error": sum(errors) / max(len(errors), 1),
        "max_absolute_error": max(errors, default=0.0),
    }


def _nearest(observed, points):
    return [
        min(observed, key=lambda pair: abs(pair[0] - x))[1]
        for x in points
    ]


def _summarize(rows):
    return {
        "tasks_scored": len(rows),
        "median_exact_rate": median([r["exact_rate"] for r in rows]) if rows else None,
        "median_mae": median([r["mean_absolute_error"] for r in rows]) if rows else None,
        "median_max_error": median([r["max_absolute_error"] for r in rows]) if rows else None,
    }


def run(tasks: int = 100, seed: int = 20261219) -> dict:
    if tasks < 1:
        raise ValueError("tasks must be positive")
    rng = random.Random(seed)
    scores = {
        "piecewise_affine": [],
        "global_affine": [],
        "nearest_neighbor": [],
    }
    scored_tasks = 0
    recovered = 0

    for _ in range(tasks):
        threshold = Fraction(rng.randrange(-4, 5), 1)
        left = (Fraction(rng.choice([-3, -2, -1, 1, 2, 3])), Fraction(rng.randrange(-5, 6)))
        right = (Fraction(rng.choice([-3, -2, -1, 1, 2, 3])), Fraction(rng.randrange(-5, 6)))
        if left == right:
            right = (right[0] + 1, right[1])

        train_x = sorted(set(Fraction(x) for x in rng.sample(range(-12, 13), 12)))
        examples = [
            ([int(x)], [int(_truth(x, threshold, left, right))])
            for x in train_x
            if _truth(x, threshold, left, right).denominator == 1
        ]
        if len(examples) < 6:
            continue

        scored_tasks += 1
        piecewise = discover_piecewise_affine_primitive(examples)
        affine = discover_affine_primitive(examples)
        observed = [(Fraction(x[0]), Fraction(y[0])) for x, y in examples]
        test_x = [Fraction(rng.randrange(-20, 21), 2) for _ in range(80)]
        expected = [_truth(x, threshold, left, right) for x in test_x]

        if piecewise is not None:
            predictions = [
                piecewise.left.slope * x + piecewise.left.intercept
                if x <= piecewise.threshold
                else piecewise.right.slope * x + piecewise.right.intercept
                for x in test_x
            ]
            scores["piecewise_affine"].append(_metrics(predictions, expected))
            recovered += 1

        # Score the global-affine baseline only when it actually fits a global
        # affine model. Never silently replace it with a different algorithm.
        if affine is not None:
            predictions = [affine.slope * x + affine.intercept for x in test_x]
            scores["global_affine"].append(_metrics(predictions, expected))

        scores["nearest_neighbor"].append(
            _metrics(_nearest(observed, test_x), expected)
        )

    return {
        "configuration": {
            "requested_tasks": tasks,
            "scored_tasks": scored_tasks,
            "seed": seed,
            "heldout_points_per_task": 80,
        },
        "piecewise_parameter_recovery": {
            "tasks_recovered": recovered,
            "recovery_rate": recovered / max(scored_tasks, 1),
        },
        "results": {name: _summarize(rows) for name, rows in scores.items()},
        "scope": "synthetic noiseless two-regime affine functions; integer training observations and fractional/integer held-out values",
        "limitations": [
            "The piecewise learner is exact-data and may reject tasks when training samples do not identify both regimes.",
            "The nearest-neighbor baseline is intentionally simple.",
            "Global affine metrics include only tasks for which a global affine model is discovered.",
            "This is not a comparison against modern regression or symbolic-regression systems.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261219)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.seed), indent=2))


if __name__ == "__main__":
    main()
