"""Compare exact sparse affine discovery with a full dense affine fit."""
from __future__ import annotations

import argparse
import json
import random
from fractions import Fraction
from statistics import mean

from research.nra_event.sparse_affine_discovery import (
    _unique_solution,
    discover_sparse_affine_map,
)


def run(tasks: int = 20, seed: int = 20261217) -> dict:
    rng = random.Random(seed)
    sparse_exact = dense_exact = 0
    sparse_parameters = []
    dense_parameters = []
    sparse_ops = []
    dense_ops = []
    discovery_candidates = []

    for _ in range(tasks):
        dimensions, outputs, support = 12, 6, 2
        rules = []
        for _output in range(outputs):
            features = tuple(sorted(rng.sample(range(dimensions), support)))
            weights = tuple(rng.choice([-3, -2, -1, 1, 2, 3]) for _ in features)
            bias = rng.randint(-4, 4)
            rules.append((features, bias, weights))

        def target(x):
            return tuple(
                bias + sum(w * x[i] for i, w in zip(features, weights))
                for features, bias, weights in rules
            )

        train_x = [
            tuple(rng.randint(-5, 5) for _ in range(dimensions))
            for _ in range(24)
        ]
        held_x = [
            tuple(rng.randint(-5, 5) for _ in range(dimensions))
            for _ in range(64)
        ]
        train = [(x, target(x)) for x in train_x]
        expected = [target(x) for x in held_x]

        sparse = discover_sparse_affine_map(train, max_features=support)
        if sparse is not None:
            sparse_exact += sum(
                tuple(sparse.apply(x)) == tuple(map(Fraction, y))
                for x, y in zip(held_x, expected)
            ) / len(expected) == 1
            sparse_parameters.append(sparse.parameter_count)
            sparse_ops.append(sparse.multiply_add_count)
            discovery_candidates.append(sparse.candidate_subsets_examined)

        dense_rules = []
        for output_index in range(outputs):
            rows = [(x, y[output_index]) for x, y in train]
            coefficients = _unique_solution(rows, tuple(range(dimensions)), dimensions)
            dense_rules.append(coefficients)
        dense_ok = all(rule is not None for rule in dense_rules)
        if dense_ok:
            dense_exact += all(
                tuple(
                    rule[0] + sum((rule[i + 1] * x[i] for i in range(dimensions)), Fraction(0))
                    for rule in dense_rules
                ) == tuple(map(Fraction, target(x)))
                for x in held_x
            )
            dense_parameters.append(outputs * (dimensions + 1))
            dense_ops.append(outputs * dimensions)

    return {
        "seed": seed,
        "tasks": tasks,
        "dimensions": 12,
        "outputs": 6,
        "true_support_per_output": 2,
        "training_examples": 24,
        "heldout_vectors_per_task": 64,
        "sparse_exact_tasks": sparse_exact,
        "dense_exact_tasks": dense_exact,
        "sparse_mean_parameters": mean(sparse_parameters) if sparse_parameters else None,
        "dense_parameters": mean(dense_parameters) if dense_parameters else None,
        "sparse_mean_multiply_adds": mean(sparse_ops) if sparse_ops else None,
        "dense_multiply_adds": mean(dense_ops) if dense_ops else None,
        "mean_support_candidates_examined": mean(discovery_candidates) if discovery_candidates else None,
        "scope": "synthetic noiseless sparse affine vector maps; known maximum support bound",
        "limitations": [
            "The learner assumes an affine map and a maximum support bound.",
            "Exact arithmetic and independent random inputs; no noise or distribution shift.",
            "Candidate-search cost is reported separately from inference multiply-adds.",
            "This is sparse system identification, not a transformer replacement result.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=20)
    parser.add_argument("--seed", type=int, default=20261217)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.seed), indent=2))
