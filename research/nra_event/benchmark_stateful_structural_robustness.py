"""Structural robustness benchmark for evidence-ranked Mealy state merging.

Varies input/output alphabet cardinality while holding learner inputs paired.
Synthetic deterministic machines only; this is not a general intelligence test.
"""
from __future__ import annotations

import argparse
import json
import random
from statistics import median
from time import perf_counter
from typing import Sequence

from research.nra_event.benchmark_stateful_sample_efficiency import (
    PrefixTree, _reachable_minimal_mealy, _score, _model_bytes,
)
from research.nra_event.sequence_split import sample_disjoint_sequences
from research.nra_event.stateful_primitives import discover_stateful_primitive
from research.nra_event.stateful_edsm import discover_edsm_mealy


def make_machine(
    rng: random.Random, states: int, alphabet_size: int, output_size: int
):
    if min(states, alphabet_size, output_size) < 1:
        raise ValueError("states and alphabet/output sizes must be positive")
    transitions = [
        [rng.randrange(states) for _ in range(alphabet_size)]
        for _ in range(states)
    ]
    outputs = [
        [rng.randrange(output_size) for _ in range(alphabet_size)]
        for _ in range(states)
    ]
    return _reachable_minimal_mealy(transitions, outputs, states)


def run(
    tasks: int = 8,
    seeds: Sequence[int] = (20261225, 20261226, 20261227),
    state_sizes: Sequence[int] = (4, 8),
    alphabet_sizes: Sequence[int] = (2, 3, 4),
    output_sizes: Sequence[int] = (2, 4),
    budgets: Sequence[int] = (4, 16, 32),
    train_length: int = 8,
    test_sequences: int = 100,
) -> dict:
    dimensions = (seeds, state_sizes, alphabet_sizes, output_sizes, budgets)
    if tasks < 1 or any(not values for values in dimensions):
        raise ValueError("tasks and all experiment dimensions must be non-empty")
    if len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be unique")
    if any(value < 1 for values in (state_sizes, alphabet_sizes, output_sizes, budgets) for value in values):
        raise ValueError("all dimensions must be positive")
    if train_length < 1 or test_sequences < 1:
        raise ValueError("train_length and test_sequences must be positive")

    learners = (
        ("prefix_tree", PrefixTree),
        ("state_merging", discover_stateful_primitive),
        ("edsm_mealy", discover_edsm_mealy),
    )
    runs = []
    grouped: dict[tuple, list[dict]] = {}
    for alphabet in alphabet_sizes:
        for output_size in output_sizes:
            for states in state_sizes:
                for seed in seeds:
                    root = random.Random(seed ^ (alphabet << 20) ^ (output_size << 12) ^ states)
                    task_rows = []
                    for task in range(tasks):
                        machine_seed = root.randrange(2**32)
                        machine_rng = random.Random(machine_seed)
                        data_rng = random.Random(machine_seed ^ 0x9E3779B9)
                        oracle = make_machine(machine_rng, states, alphabet, output_size)
                        train_inputs, heldout_inputs = sample_disjoint_sequences(
                            data_rng, train_count=max(budgets), test_count=test_sequences,
                            sequence_length=train_length, alphabet_size=alphabet,
                        )
                        episodes = [(inputs, oracle(inputs)) for inputs in train_inputs]
                        heldout = [(inputs, oracle(inputs)) for inputs in heldout_inputs]
                        train_test_overlap = len(set(train_inputs) & set(heldout_inputs))
                        for budget in budgets:
                            for learner_name, learner in learners:
                                start = perf_counter()
                                model = learner(episodes[:budget])
                                build_ms = (perf_counter() - start) * 1000
                                if model is None:
                                    valid = False
                                    score = {
                                        "exact_rate": 0.0, "defined_rate": 0.0,
                                        "event_accuracy_on_defined": 0.0, "event_coverage": 0.0,
                                    }
                                    model_states = None
                                    serialized_bytes = 0
                                    predict_ms = 0.0
                                else:
                                    valid = True
                                    start = perf_counter()
                                    score = _score(model, heldout)
                                    predict_ms = (perf_counter() - start) * 1000
                                    model_states = model.state_count
                                    serialized_bytes = _model_bytes(model)
                                row = {
                                    "task": task, "budget": budget, "learner": learner_name,
                                    "valid": valid, "nominal_states": states,
                                    "reachable_states": oracle.reachable_states,
                                    "minimal_states": oracle.minimal_states,
                                    "states": model_states,
                                    "serialized_bytes": serialized_bytes,
                                    "build_ms": build_ms, "predict_ms": predict_ms,
                                    "train_test_sequence_overlap": train_test_overlap,
                                    "unique_train_sequences": len(set(train_inputs)),
                                    "unique_heldout_sequences": len(set(heldout_inputs)),
                                    **score,
                                }
                                task_rows.append(row)
                                grouped.setdefault((alphabet, output_size, states, budget, learner_name), []).append(
                                    {"seed": seed, **row}
                                )
                    runs.append({
                        "seed": seed, "input_alphabet_size": alphabet,
                        "output_alphabet_size": output_size, "nominal_states": states,
                        "results": task_rows,
                    })

    metrics = ("exact_rate", "defined_rate", "event_accuracy_on_defined",
               "event_coverage", "states", "serialized_bytes", "build_ms", "predict_ms",
               "valid_rate")
    aggregate = []
    for key, rows in sorted(grouped.items()):
        alphabet, output_size, states, budget, learner = key
        per_seed = []
        for seed in seeds:
            seed_rows = [row for row in rows if row["seed"] == seed]
            if seed_rows:
                seed_summary = {
                    metric: median([row[metric] for row in seed_rows])
                    for metric in metrics if metric != "valid_rate"
                }
                seed_summary["valid_rate"] = (
                    sum(bool(row["valid"]) for row in seed_rows) / len(seed_rows)
                )
                per_seed.append(seed_summary)
            else:
                per_seed.append(None)
        summary = {}
        for metric in metrics:
            values = [row[metric] for row in per_seed if row is not None]
            center = median(values) if values else None
            summary[metric] = {
                "median_across_seed_medians": center,
                "mad_across_seed_medians": median([abs(value - center) for value in values]) if values else None,
            }
        aggregate.append({
            "input_alphabet_size": alphabet, "output_alphabet_size": output_size,
            "nominal_states": states, "budget": budget, "learner": learner,
            "seed_count": len([row for row in per_seed if row is not None]),
            **summary,
        })
    return {
        "configuration": {
            "tasks_per_configuration_per_seed": tasks, "seeds": list(seeds),
            "nominal_state_sizes": list(state_sizes),
            "input_alphabet_sizes": list(alphabet_sizes),
            "output_alphabet_sizes": list(output_sizes), "budgets": list(budgets),
            "train_episode_length": train_length, "heldout_sequences_per_task": test_sequences,
            "evaluation": "same-horizon; identical training and held-out sequences across learners",
            "sequence_split_protocol": "unique training and held-out input sequences; zero exact overlap",
            "sequence_space_capacity_by_alphabet": {
                str(alphabet): alphabet ** train_length for alphabet in alphabet_sizes
            },
            "aggregation": "median and MAD across per-seed task medians; invalid fits retained with zero exact score and valid_rate",
        },
        "runs": runs, "aggregate": aggregate,
        "scope": "synthetic deterministic Mealy machines; structural robustness only",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=8)
    parser.add_argument("--seeds", type=int, nargs="+", default=[20261225, 20261226, 20261227])
    parser.add_argument("--state-sizes", type=int, nargs="+", default=[4, 8])
    parser.add_argument("--alphabet-sizes", type=int, nargs="+", default=[2, 3, 4])
    parser.add_argument("--output-sizes", type=int, nargs="+", default=[2, 4])
    parser.add_argument("--budgets", type=int, nargs="+", default=[4, 16, 32])
    parser.add_argument("--train-length", type=int, default=8)
    parser.add_argument("--test-sequences", type=int, default=100)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    payload = json.dumps(run(
        tasks=args.tasks, seeds=args.seeds, state_sizes=args.state_sizes,
        alphabet_sizes=args.alphabet_sizes, output_sizes=args.output_sizes,
        budgets=args.budgets, train_length=args.train_length,
        test_sequences=args.test_sequences,
    ), indent=2)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
