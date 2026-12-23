"""G6 exploratory noise mitigation via repeated-trace majority denoising.

Each method receives the same total budget: 16 episodes × 8 events = 128
training event symbols. The repeated-query condition uses five unique input
sequences repeated three times plus one additional sequence. Majority voting
is applied per output position to the five repeated groups before learning.
This is an exploratory acquisition/denoising strategy, not a replacement for
the frozen G6 corruption audit.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
from pathlib import Path
from typing import Sequence

import numpy as np

from research.nra_event.benchmark_stateful_sample_efficiency import (
    PrefixTree,
    _random_mealy_machine,
    _score,
)
from research.nra_event.stateful_edsm import discover_edsm_mealy
from research.nra_event.stateful_primitives import discover_stateful_primitive

DEFAULT_SEEDS = tuple(range(20280401, 20280431))
NOISE_RATES = (0.0, 0.01, 0.05, 0.10)
DATASETS = ("random_independent_raw", "repeated_raw", "repeated_majority_denoised")
LEARNERS = ("prefix_tree", "state_merging", "edsm_mealy")
BOOTSTRAP_REPLICATES = 10_000
TRAIN_EPISODES = 16
TRAIN_LENGTH = 8
HELDOUT_SEQUENCES = 100
HELDOUT_LENGTH = 8


def _unique_sequences(rng: random.Random, count: int, length: int) -> list[tuple[int, ...]]:
    values = set()
    while len(values) < count:
        values.add(tuple(rng.randrange(2) for _ in range(length)))
    return sorted(values)


def _corrupt(outputs: Sequence[int], rng: random.Random, rate: float) -> tuple[int, ...]:
    return tuple((1 - value) if rng.random() < rate else value for value in outputs)


def _build_training_designs(
    truth, independent_inputs, repeated_unique, noise_rng: random.Random, rate: float
):
    independent_raw = [
        (inputs, _corrupt(truth(inputs), noise_rng, rate))
        for inputs in independent_inputs
    ]

    repeated_raw = []
    repeated_groups = []
    for inputs in repeated_unique[:5]:
        group = [
            (inputs, _corrupt(truth(inputs), noise_rng, rate))
            for _ in range(3)
        ]
        repeated_groups.append(group)
        repeated_raw.extend(group)
    repeated_raw.append((
        repeated_unique[5],
        _corrupt(truth(repeated_unique[5]), noise_rng, rate),
    ))

    denoised = []
    for group in repeated_groups:
        inputs = group[0][0]
        outputs = tuple(
            1 if sum(trace[1][position] for trace in group) >= 2 else 0
            for position in range(TRAIN_LENGTH)
        )
        denoised.append((inputs, outputs))
    denoised.append(repeated_raw[-1])
    return {
        "random_independent_raw": independent_raw,
        "repeated_raw": repeated_raw,
        "repeated_majority_denoised": denoised,
    }


def _fit(learner, traces, heldout):
    try:
        model = learner(traces)
    except ValueError:
        model = None
    if model is None:
        return {
            "exact_rate": 0.0,
            "defined_rate": 0.0,
            "state_count": None,
            "fit_rejected": True,
        }
    score = _score(model, heldout)
    return {
        "exact_rate": float(score["exact_rate"]),
        "defined_rate": float(score["defined_rate"]),
        "state_count": getattr(model, "state_count", None),
        "fit_rejected": False,
    }


def _seed_run(
    seed: int,
    tasks: int = 20,
    heldout_count: int = HELDOUT_SEQUENCES,
) -> dict:
    if tasks < 1 or heldout_count < 1:
        raise ValueError("tasks and heldout_count must be positive")
    root = random.Random(seed)
    task_rows = []
    for task in range(tasks):
        machine_rng = random.Random(root.randrange(2**32))
        data_rng = random.Random(root.randrange(2**32))
        truth = _random_mealy_machine(machine_rng, states=4, alphabet=2)
        heldout = []
        for _ in range(heldout_count):
            inputs = tuple(data_rng.randrange(2) for _ in range(HELDOUT_LENGTH))
            heldout.append((inputs, truth(inputs)))

        input_design_rng = random.Random(root.randrange(2**32))
        independent_inputs = _unique_sequences(input_design_rng, TRAIN_EPISODES, TRAIN_LENGTH)
        repeated_unique = _unique_sequences(input_design_rng, 6, TRAIN_LENGTH)
        for rate_index, rate in enumerate(NOISE_RATES):
            noise_rng = random.Random(seed * 1_000_003 + task * 101 + rate_index)
            designs = _build_training_designs(
                truth, independent_inputs, repeated_unique, noise_rng, rate
            )
            for dataset, traces in designs.items():
                if dataset == "repeated_majority_denoised":
                    observed_episodes = 16
                    learner_input_traces = len(traces)
                else:
                    observed_episodes = len(traces)
                    learner_input_traces = len(traces)
                if observed_episodes != TRAIN_EPISODES:
                    raise AssertionError("all methods must consume 16 raw training episodes")
                if observed_episodes * TRAIN_LENGTH != TRAIN_EPISODES * TRAIN_LENGTH:
                    raise AssertionError("training event-symbol budget mismatch")
                for learner_name, learner in (
                    ("prefix_tree", PrefixTree),
                    ("state_merging", discover_stateful_primitive),
                    ("edsm_mealy", discover_edsm_mealy),
                ):
                    result = _fit(learner, traces, heldout)
                    task_rows.append({
                        "noise_rate": rate,
                        "dataset": dataset,
                        "learner": learner_name,
                        "oracle_observation_episodes": observed_episodes,
                        "oracle_observation_symbols": observed_episodes * TRAIN_LENGTH,
                        "learner_input_traces": learner_input_traces,
                        **result,
                    })

    conditions = []
    for rate in NOISE_RATES:
        for dataset in DATASETS:
            for learner in LEARNERS:
                rows = [
                    row for row in task_rows
                    if row["noise_rate"] == rate
                    and row["dataset"] == dataset
                    and row["learner"] == learner
                ]
                state_counts = [row["state_count"] for row in rows if row["state_count"] is not None]
                conditions.append({
                    "noise_rate": rate,
                    "dataset": dataset,
                    "learner": learner,
                    "mean_exact_rate": statistics.mean(row["exact_rate"] for row in rows),
                    "mean_defined_rate": statistics.mean(row["defined_rate"] for row in rows),
                    "fit_rejections": sum(row["fit_rejected"] for row in rows),
                    "median_learned_states": statistics.median(state_counts) if state_counts else None,
                    "tasks": len(rows),
                })
    return {
        "seed": seed,
        "tasks": tasks,
        "heldout_sequences_per_task": heldout_count,
        "training_episodes_per_method": TRAIN_EPISODES,
        "training_event_symbols_per_method": TRAIN_EPISODES * TRAIN_LENGTH,
        "conditions": conditions,
    }


def summarize(rows: Sequence[dict], bootstrap_replicates: int = BOOTSTRAP_REPLICATES) -> dict:
    if len(rows) < 2 or bootstrap_replicates < 1000:
        raise ValueError("at least two seeds and 1000 bootstrap replicates are required")
    rng = np.random.default_rng(20281226)
    indices = rng.integers(0, len(rows), size=(bootstrap_replicates, len(rows)))
    keys = [
        (rate, dataset, learner)
        for rate in NOISE_RATES for dataset in DATASETS for learner in LEARNERS
    ]
    per_key = {}
    for rate, dataset, learner in keys:
        values = np.asarray([
            next(c["mean_exact_rate"] for c in row["conditions"]
                 if c["noise_rate"] == rate and c["dataset"] == dataset and c["learner"] == learner)
            for row in rows
        ], dtype=float)
        draws = values[indices].mean(axis=1)
        per_key[f"{dataset}|{learner}|{rate:.2f}"] = {
            "mean_exact_rate": float(values.mean()),
            "seed_bootstrap_95_ci": [float(x) for x in np.quantile(draws, [0.025, 0.975])],
        }

    retention = {}
    for dataset in DATASETS:
        for learner in ("state_merging", "edsm_mealy"):
            clean = []
            for row in rows:
                method_clean = next(c["mean_exact_rate"] for c in row["conditions"]
                    if c["noise_rate"] == 0.0 and c["dataset"] == dataset and c["learner"] == learner)
                baseline_clean = next(c["mean_exact_rate"] for c in row["conditions"]
                    if c["noise_rate"] == 0.0 and c["dataset"] == dataset and c["learner"] == "prefix_tree")
                clean.append(method_clean - baseline_clean)
            for rate in NOISE_RATES[1:]:
                values = []
                for row, clean_advantage in zip(rows, clean):
                    method = next(c["mean_exact_rate"] for c in row["conditions"]
                        if c["noise_rate"] == rate and c["dataset"] == dataset and c["learner"] == learner)
                    baseline = next(c["mean_exact_rate"] for c in row["conditions"]
                        if c["noise_rate"] == rate and c["dataset"] == dataset and c["learner"] == "prefix_tree")
                    values.append((method - baseline) / clean_advantage if clean_advantage > 0 else np.nan)
                finite = np.asarray([x for x in values if np.isfinite(x)], dtype=float)
                key = f"{dataset}|{learner}|{rate:.2f}"
                if len(finite):
                    retention_indices = rng.integers(
                        0, len(finite), size=(bootstrap_replicates, len(finite))
                    )
                    draws = finite[retention_indices].mean(axis=1)
                    retention[key] = {
                        "mean_advantage_retention": float(finite.mean()),
                        "seed_bootstrap_95_ci": [float(x) for x in np.quantile(draws, [0.025, 0.975])],
                        "valid_seed_count": int(len(finite)),
                    }
                else:
                    retention[key] = None

    return {
        "seed_count": len(rows),
        "tasks_per_seed": rows[0]["tasks"],
        "heldout_sequences_per_task": rows[0]["heldout_sequences_per_task"],
        "training_episodes_per_method": TRAIN_EPISODES,
        "training_event_symbols_per_method": TRAIN_EPISODES * TRAIN_LENGTH,
        "accuracy_by_condition": per_key,
        "clean_advantage_retention_vs_same-design_prefix_tree": retention,
        "interpretation": (
            "Exploratory repeat-query denoising study. Total episodes and event symbols are matched, "
            "but input-sequence diversity differs by acquisition design. Repeated observations are "
            "majority-denoised per sequence position. This does not replace the frozen G6 random-episode "
            "audit or establish G6 passage."
        ),
    }


def run_many(seeds: Sequence[int] = DEFAULT_SEEDS, tasks: int = 20) -> dict:
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        raise ValueError("at least two unique seeds are required")
    rows = [_seed_run(seed, tasks) for seed in seeds]
    return {
        "protocol": {
            "seeds": list(seeds),
            "independent_seed_count": len(seeds),
            "tasks_per_seed": tasks,
            "noise_rates": list(NOISE_RATES),
            "input_output_alphabet": "binary",
            "machine": "four-state deterministic Mealy",
            "training_episodes": TRAIN_EPISODES,
            "training_sequence_length": TRAIN_LENGTH,
            "training_event_symbols": TRAIN_EPISODES * TRAIN_LENGTH,
            "heldout_sequences_per_task": HELDOUT_SEQUENCES,
            "heldout_sequence_length": HELDOUT_LENGTH,
            "acquisition_designs": {
                "random_independent_raw": "16 independently sampled sequences",
                "repeated_raw": "five sequences repeated three times plus one extra sequence",
                "repeated_majority_denoised": "majority vote per event position over each triplicate plus the extra sequence",
            },
            "learners": list(LEARNERS),
            "bootstrap_unit": "independent seed",
            "bootstrap_replicates": BOOTSTRAP_REPLICATES,
        },
        "summary": summarize(rows),
        "per_seed": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=list(DEFAULT_SEEDS))
    parser.add_argument("--tasks", type=int, default=20)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(run_many(tuple(args.seeds), args.tasks), indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
