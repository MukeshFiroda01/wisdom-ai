"""Controlled episode-truncation benchmark for finite-state Mealy learners.

Episodes are reset-to-reset traces. Each training trace is observed only as a
prefix; held-out sequences retain the full horizon. This measures learning from
incomplete episodes, not missing internal events or noisy labels.
"""
from __future__ import annotations

import argparse
import json
import random
from statistics import median
from time import perf_counter
from typing import Sequence

from research.nra_event.benchmark_stateful_sample_efficiency import (
    PrefixTree, _random_mealy_machine, _score, _model_bytes, _task_random_streams,
)
from research.nra_event.stateful_primitives import discover_stateful_primitive
from research.nra_event.stateful_edsm import discover_edsm_mealy


def run(
    tasks: int = 12,
    seeds: Sequence[int] = (20261228, 20261229, 20261230),
    state_sizes: Sequence[int] = (4, 8),
    budgets: Sequence[int] = (16, 32, 64),
    max_prefix_lengths: Sequence[int] = (2, 4, 6, 8),
    train_episodes: int = 64,
    train_length: int = 8,
    test_sequences: int = 100,
) -> dict:
    dimensions = (seeds, state_sizes, budgets, max_prefix_lengths)
    if tasks < 1 or train_episodes < max(budgets, default=0):
        raise ValueError("tasks must be positive and train_episodes must cover every budget")
    if any(not values for values in dimensions):
        raise ValueError("all experiment dimensions must be non-empty")
    if len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be unique")
    if any(x < 1 for values in (state_sizes, budgets, max_prefix_lengths) for x in values):
        raise ValueError("state sizes, budgets, and prefix lengths must be positive")
    if max(max_prefix_lengths) > train_length or train_length < 1 or test_sequences < 1:
        raise ValueError("prefix lengths must not exceed positive train_length")

    learners = (
        ("prefix_tree", PrefixTree),
        ("state_merging", discover_stateful_primitive),
        ("edsm_mealy", discover_edsm_mealy),
    )
    runs = []
    grouped: dict[tuple, list[dict]] = {}
    for states in state_sizes:
        for seed in seeds:
            for task in range(tasks):
                task_seed = seed * 1_000_003 + task * 9_176 + states
                machine_rng, data_rng = _task_random_streams(task_seed)
                oracle = _random_mealy_machine(machine_rng, states=states)
                full_episodes = []
                uniforms = []
                for _ in range(train_episodes):
                    inputs = tuple(data_rng.randrange(2) for _ in range(train_length))
                    full_episodes.append((inputs, oracle(inputs)))
                    uniforms.append(data_rng.random())
                heldout = []
                for _ in range(test_sequences):
                    inputs = tuple(data_rng.randrange(2) for _ in range(train_length))
                    heldout.append((inputs, oracle(inputs)))

                for prefix_cap in max_prefix_lengths:
                    cut_lengths = [max(1, min(prefix_cap, int(u * prefix_cap) + 1)) for u in uniforms]
                    truncated = [
                        (events[:cut], outputs[:cut])
                        for (events, outputs), cut in zip(full_episodes, cut_lengths)
                    ]
                    for budget in budgets:
                        training = truncated[:budget]
                        observed_events = sum(len(events) for events, _ in training)
                        for learner_name, learner in learners:
                            start = perf_counter()
                            model = learner(training)
                            build_ms = (perf_counter() - start) * 1000
                            row = {
                                "seed": seed, "task": task, "nominal_states": states,
                                "prefix_cap": prefix_cap, "budget": budget,
                                "learner": learner_name, "observed_events": observed_events,
                                "valid": model is not None,
                            }
                            if model is not None:
                                start = perf_counter()
                                score = _score(model, heldout)
                                predict_ms = (perf_counter() - start) * 1000
                                row.update({
                                    "states": model.state_count,
                                    "serialized_bytes": _model_bytes(model),
                                    "build_ms": build_ms,
                                    "predict_ms": predict_ms,
                                    **score,
                                })
                            grouped.setdefault((states, prefix_cap, budget, learner_name), []).append(row)
                            runs.append(row)

    aggregate = []
    for key, rows in sorted(grouped.items()):
        states, prefix_cap, budget, learner_name = key
        seed_rows = []
        for seed in seeds:
            current = [r for r in rows if r["seed"] == seed and r["valid"]]
            if current:
                seed_rows.append({
                    metric: median([r[metric] for r in current])
                    for metric in ("exact_rate", "defined_rate", "event_accuracy_on_defined",
                                   "event_coverage", "observed_events", "states",
                                   "serialized_bytes", "build_ms", "predict_ms")
                })
        summary = {}
        for metric in ("exact_rate", "defined_rate", "event_accuracy_on_defined",
                       "event_coverage", "observed_events", "states",
                       "serialized_bytes", "build_ms", "predict_ms"):
            values = [r[metric] for r in seed_rows]
            center = median(values) if values else None
            summary[metric] = {
                "median_across_seed_medians": center,
                "mad_across_seed_medians": median([abs(x - center) for x in values]) if values else None,
            }
        aggregate.append({
            "nominal_states": states, "max_prefix_length": prefix_cap,
            "budget": budget, "learner": learner_name,
            "valid_seed_count": len(seed_rows), **summary,
        })
    return {
        "configuration": {
            "tasks_per_state_size_per_seed": tasks, "seeds": list(seeds),
            "nominal_state_sizes": list(state_sizes), "budgets": list(budgets),
            "max_prefix_lengths": list(max_prefix_lengths),
            "train_episodes": train_episodes, "train_episode_length": train_length,
            "heldout_sequences_per_task": test_sequences,
            "heldout_sequence_length": train_length,
            "evaluation": "training episodes are randomly prefix-truncated; held-out sequences use full horizon",
            "aggregation": "median and MAD across seed-level task medians; no task pooling across seeds",
            "scope": "synthetic deterministic random Mealy machines; no internal missing events or noisy labels",
        },
        "runs": runs, "aggregate": aggregate,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=12)
    parser.add_argument("--seeds", type=int, nargs="+", default=[20261228, 20261229, 20261230])
    parser.add_argument("--state-sizes", type=int, nargs="+", default=[4, 8])
    parser.add_argument("--budgets", type=int, nargs="+", default=[16, 32, 64])
    parser.add_argument("--max-prefix-lengths", type=int, nargs="+", default=[2, 4, 6, 8])
    parser.add_argument("--train-episodes", type=int, default=64)
    parser.add_argument("--train-length", type=int, default=8)
    parser.add_argument("--test-sequences", type=int, default=100)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    payload = json.dumps(run(
        tasks=args.tasks, seeds=args.seeds, state_sizes=args.state_sizes,
        budgets=args.budgets, max_prefix_lengths=args.max_prefix_lengths,
        train_episodes=args.train_episodes, train_length=args.train_length,
        test_sequences=args.test_sequences,
    ), indent=2)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
