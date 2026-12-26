"""Paired multi-seed G6 evaluation on strictly disjoint input sequences.

The original IID-with-replacement benchmark remains unchanged. This sweep
repeats the same learner/task protocol with unique train and held-out inputs,
and aggregates per-seed medians rather than pooling tasks across seeds.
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
    "median_serialized_bytes",
    "median_build_ms",
    "median_predict_ms",
)


def run_disjoint_sweep(
    tasks: int = 20,
    seeds: Sequence[int] = (20261223, 20261224, 20261225),
    state_sizes: Sequence[int] = (4, 8),
    budgets: Sequence[int] = (4, 8, 16, 32, 64),
    train_length: int = 8,
    test_sequences: int = 100,
) -> dict:
    if tasks < 1 or not seeds or not state_sizes or not budgets:
        raise ValueError("tasks, seeds, state_sizes, and budgets must be non-empty")
    if len(set(seeds)) != len(seeds) or len(set(state_sizes)) != len(state_sizes):
        raise ValueError("seeds and state_sizes must be unique")
    if len(set(budgets)) != len(budgets):
        raise ValueError("budgets must be unique")
    if any(type(seed) is not int for seed in seeds):
        raise ValueError("seeds must be integers")
    if any(value < 1 for value in (*state_sizes, *budgets)):
        raise ValueError("state sizes and budgets must be positive")
    if train_length < 1 or test_sequences < 1:
        raise ValueError("train_length and test_sequences must be positive")
    capacity = 2 ** train_length
    if max(budgets) + test_sequences > capacity:
        raise ValueError(
            f"strict binary split needs max(budgets)+test_sequences <= {capacity}"
        )

    runs = []
    grouped: dict[tuple[int, str, int, str], list[dict]] = {}
    for states in state_sizes:
        for seed in seeds:
            result = run(
                tasks=tasks,
                budgets=tuple(budgets),
                train_length=train_length,
                test_sequences=test_sequences,
                seed=seed,
                random_mealy_states=states,
                disjoint_sequences=True,
            )
            config = result["configuration"]
            if config["sequence_split_protocol"] != "strict_unique_disjoint":
                raise AssertionError("benchmark did not use strict disjoint protocol")
            random_mealy_rows = [
                row for row in result["summary"] if row["family"] == "random_mealy"
            ]
            # The modular generator does not use random_mealy_states. It is
            # therefore recorded once per seed, not duplicated under each
            # random-Mealy state tier.
            modular_control_rows = (
                [row for row in result["summary"] if row["family"] == "modular"]
                if states == state_sizes[0] else []
            )
            runs.append({
                "seed": seed,
                "random_mealy_nominal_states": states,
                "configuration": config,
                "summary": random_mealy_rows,
                "modular_control_summary": modular_control_rows,
            })
            for row in random_mealy_rows:
                key = (states, row["family"], row["budget"], row["learner"])
                grouped.setdefault(key, []).append({"seed": seed, **row})
            for row in modular_control_rows:
                key = (None, row["family"], row["budget"], row["learner"])
                grouped.setdefault(key, []).append({"seed": seed, **row})

    aggregate = []
    for (states, family, budget, learner), rows in sorted(
        grouped.items(), key=lambda item: (-1 if item[0][0] is None else item[0][0], item[0][1:])
    ):
        metrics = {}
        for metric in METRICS:
            values = [
                row[metric] for row in rows
                if row.get(metric) is not None
            ]
            center = median(values) if values else None
            metrics[metric] = {
                "median_across_seed_medians": center,
                "mad_across_seed_medians": (
                    median([abs(value - center) for value in values])
                    if values else None
                ),
                "valid_seed_count": len(values),
                "seed_values": [
                    {"seed": row["seed"], "value": row.get(metric)}
                    for row in rows
                ],
            }
        overlap_values = [
            row["mean_train_test_sequence_overlap_per_task"]
            for row in rows
        ]
        aggregate.append({
            "random_mealy_nominal_states": states,
            "family": family,
            "budget": budget,
            "learner": learner,
            "seed_count": len(rows),
            "maximum_mean_train_test_overlap_per_task": max(overlap_values),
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
            "sequence_split_protocol": "strict_unique_disjoint",
            "binary_sequence_space_capacity": capacity,
            "aggregation": "median and MAD across per-seed task medians; no task pooling",
        },
        "runs": runs,
        "aggregate": aggregate,
        "invariant": "train/test exact sequence overlap is zero by construction",
        "scope": "synthetic deterministic Mealy machines; strict unseen-input generalization only",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=20)
    parser.add_argument("--seeds", type=int, nargs="+", default=[20261223, 20261224, 20261225])
    parser.add_argument("--state-sizes", type=int, nargs="+", default=[4, 8])
    parser.add_argument("--budgets", type=int, nargs="+", default=[4, 8, 16, 32, 64])
    parser.add_argument("--train-length", type=int, default=8)
    parser.add_argument("--test-sequences", type=int, default=100)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    payload = json.dumps(run_disjoint_sweep(
        tasks=args.tasks, seeds=args.seeds, state_sizes=args.state_sizes,
        budgets=args.budgets, train_length=args.train_length,
        test_sequences=args.test_sequences,
    ), indent=2)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
