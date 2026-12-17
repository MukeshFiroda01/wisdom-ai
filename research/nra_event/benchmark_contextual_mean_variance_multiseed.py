"""Run the contextual-mean/WLS benchmark across independent random seeds.

Each seed is reported separately. This intentionally avoids pooling selected-task
subsets across seeds or hiding abstentions in a single aggregate number.
"""
from __future__ import annotations

import argparse
import json

from research.nra_event.benchmark_contextual_mean_variance import run


def run_seeds(
    tasks: int = 12,
    seeds: tuple[int, ...] = (20261218, 20261219, 20261220),
    train_size: int = 500,
    validation_size: int = 2000,
    test_size: int = 2000,
) -> dict:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be a non-empty sequence of unique integers")
    results = [
        run(
            tasks=tasks,
            train_size=train_size,
            validation_size=validation_size,
            test_size=test_size,
            seed=seed,
        )
        for seed in seeds
    ]
    return {
        "seeds": list(seeds),
        "tasks_per_family_per_seed": tasks,
        "train_size": train_size,
        "validation_size": validation_size,
        "test_size": test_size,
        "results_by_seed": results,
        "aggregation_policy": (
            "No pooled estimate: report each seed separately because contextual "
            "abstention changes the evaluated task subset."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=12)
    parser.add_argument("--seeds", type=int, nargs="+", default=[20261218, 20261219, 20261220])
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--validation-size", type=int, default=2000)
    parser.add_argument("--test-size", type=int, default=2000)
    args = parser.parse_args()
    print(json.dumps(run_seeds(
        tasks=args.tasks,
        seeds=tuple(args.seeds),
        train_size=args.train_size,
        validation_size=args.validation_size,
        test_size=args.test_size,
    ), indent=2))
