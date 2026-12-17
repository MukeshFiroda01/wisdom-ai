"""Aggregate stateful sample-efficiency runs across seeds and complexity tiers.

Each seed-level run remains intact in the output. Cross-seed summaries aggregate
per-seed medians, avoiding pseudo-replication of tasks from a single seed.
"""
from __future__ import annotations

import argparse
import json
from statistics import median
from typing import Sequence

from research.nra_event.benchmark_stateful_sample_efficiency import run

METRICS = (
    "median_exact_rate",
    "median_defined_rate",
    "median_event_accuracy_on_defined",
    "median_event_coverage",
    "median_states",
    "median_generator_minimal_states",
    "median_serialized_bytes",
    "median_build_ms",
    "median_predict_ms",
)


def run_sweep(
    tasks: int = 30,
    seeds: Sequence[int] = (20261217, 20261218, 20261219),
    state_sizes: Sequence[int] = (4, 8, 16, 32),
    budgets: Sequence[int] = (4, 8, 16, 32, 64, 128),
    train_length: int = 8,
    test_sequences: int = 100,
) -> dict:
    if tasks < 1 or not seeds or not state_sizes or not budgets:
        raise ValueError("tasks, seeds, state_sizes, and budgets must be non-empty/positive")
    if len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be unique")
    if len(set(state_sizes)) != len(state_sizes):
        raise ValueError("state_sizes must be unique")
    if len(set(budgets)) != len(budgets):
        raise ValueError("budgets must be unique")
    if any(size < 1 for size in state_sizes) or any(budget < 1 for budget in budgets):
        raise ValueError("state sizes and budgets must be positive")
    if train_length < 1 or test_sequences < 1:
        raise ValueError("train_length and test_sequences must be positive")

    runs = []
    grouped: dict[tuple, list[dict]] = {}
    for states in state_sizes:
        for seed in seeds:
            result = run(
                tasks=tasks,
                budgets=tuple(budgets),
                train_length=train_length,
                test_sequences=test_sequences,
                seed=seed,
                random_mealy_states=states,
            )
            runs.append({
                "seed": seed,
                "random_mealy_nominal_states": states,
                "configuration": result["configuration"],
                "summary": result["summary"],
            })
            for row in result["summary"]:
                key = (states, row["family"], row["budget"], row["learner"])
                grouped.setdefault(key, []).append({"seed": seed, **row})

    aggregate = []
    for (states, family, budget, learner), rows in sorted(grouped.items()):
        metrics = {}
        for metric in METRICS:
            seed_values = [
                {"seed": row["seed"], "value": row[metric]}
                for row in rows
            ]
            values = [item["value"] for item in seed_values if item["value"] is not None]
            center = median(values) if values else None
            metrics[metric] = {
                "median_across_seed_medians": center,
                "mad_across_seed_medians": (
                    median([abs(value - center) for value in values])
                    if values else None
                ),
                "valid_seed_count": len(values),
                "seed_values": seed_values,
            }
        aggregate.append({
            "random_mealy_nominal_states": states,
            "family": family,
            "budget": budget,
            "learner": learner,
            "seed_count": len(rows),
            **metrics,
        })

    return {
        "configuration": {
            "tasks_per_family_per_seed": tasks,
            "seeds": list(seeds),
            "random_mealy_nominal_state_tiers": list(state_sizes),
            "budgets": list(budgets),
            "train_episode_length": train_length,
            "heldout_sequences_per_task": test_sequences,
            "aggregation": "median and MAD across per-seed task medians; tasks are not pooled across seeds",
        },
        "runs": runs,
        "aggregate": aggregate,
        "scope": "synthetic deterministic Mealy machines; not a general intelligence benchmark",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=30)
    parser.add_argument("--seeds", type=int, nargs="+", default=[20261217, 20261218, 20261219])
    parser.add_argument("--state-sizes", type=int, nargs="+", default=[4, 8, 16, 32])
    parser.add_argument("--budgets", type=int, nargs="+", default=[4, 8, 16, 32, 64, 128])
    parser.add_argument("--train-length", type=int, default=8)
    parser.add_argument("--test-sequences", type=int, default=100)
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()
    payload = json.dumps(run_sweep(
        tasks=args.tasks,
        seeds=args.seeds,
        state_sizes=args.state_sizes,
        budgets=args.budgets,
        train_length=args.train_length,
        test_sequences=args.test_sequences,
    ), indent=2)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
