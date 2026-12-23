"""G6 stress audit: corrupted output observations for deterministic Mealy learning.

This is a negative-capability audit. It measures exact recovery, coverage,
abstention and wrong accepted models under controlled output flips. The
deterministic learners are not assumed to be noise tolerant.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Sequence

import numpy as np

from research.nra_event.benchmark_stateful_sample_efficiency import (
    PrefixTree,
    _random_mealy_machine,
    _score,
    _task_random_streams,
)
from research.nra_event.stateful_primitives import discover_stateful_primitive
from research.nra_event.stateful_edsm import discover_edsm_mealy

SEEDS = tuple(range(20270181, 20270211))
NOISE_RATES = (0.0, 0.01, 0.05, 0.10)
LEARNERS = (
    ("prefix_tree", PrefixTree),
    ("state_merging", discover_stateful_primitive),
    ("edsm_mealy", discover_edsm_mealy),
)


def _corrupt(traces, rate: float, rng: random.Random):
    corrupted = []
    flips = 0
    total = 0
    for events, outputs in traces:
        changed = []
        for output in outputs:
            total += 1
            if rng.random() < rate:
                changed.append(1 - int(output))
                flips += 1
            else:
                changed.append(int(output))
        corrupted.append((events, tuple(changed)))
    return corrupted, flips, total


def _bootstrap_ci(values: Sequence[float], seed: int, replicates: int):
    array = np.asarray(values, dtype=np.float64)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(array), size=(replicates, len(array)))
    means = array[draws].mean(axis=1)
    low, high = np.quantile(means, [0.025, 0.975])
    return [float(low), float(high)]


def run(
    seeds: Sequence[int] = SEEDS,
    tasks_per_seed: int = 20,
    train_episodes: int = 16,
    train_length: int = 8,
    test_sequences: int = 100,
    noise_rates: Sequence[float] = NOISE_RATES,
    bootstrap_replicates: int = 10000,
):
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be non-empty and unique")
    if tasks_per_seed < 1 or train_episodes < 1 or train_length < 1 or test_sequences < 1:
        raise ValueError("all task and sequence dimensions must be positive")
    if not noise_rates or 0.0 not in noise_rates or any(not 0.0 <= rate <= 1.0 for rate in noise_rates):
        raise ValueError("noise rates must include clean 0.0 and remain in [0,1]")
    if bootstrap_replicates < 1000:
        raise ValueError("bootstrap_replicates must be >=1000")

    seed_rows = []
    per_task = []
    for seed in seeds:
        for task in range(tasks_per_seed):
            machine_seed = seed * 1009 + task * 9176 + 31
            machine_rng, data_rng = _task_random_streams(machine_seed)
            oracle = _random_mealy_machine(machine_rng, states=4, alphabet=2)
            clean = []
            for _ in range(train_episodes):
                events = tuple(data_rng.randrange(2) for _ in range(train_length))
                clean.append((events, oracle(events)))
            heldout = []
            for _ in range(test_sequences):
                events = tuple(data_rng.randrange(2) for _ in range(train_length))
                heldout.append((events, oracle(events)))

            for rate_index, rate in enumerate(noise_rates):
                corrupted, flips, observed = _corrupt(
                    clean,
                    float(rate),
                    random.Random(machine_seed ^ (rate_index * 0x9E3779B9)),
                )
                for learner_name, learner in LEARNERS:
                    model = None
                    error = None
                    try:
                        model = learner(corrupted)
                    except (ValueError, ArithmeticError) as exc:
                        error = type(exc).__name__
                    valid = model is not None
                    score = _score(model, heldout) if valid else {
                        "exact_rate": 0.0,
                        "defined_rate": 0.0,
                        "event_accuracy_on_defined": 0.0,
                        "event_coverage": 0.0,
                    }
                    row = {
                        "seed": int(seed),
                        "task": int(task),
                        "noise_rate": float(rate),
                        "learner": learner_name,
                        "valid": valid,
                        "abstention_reason": error,
                        "observed_output_flips": flips,
                        "observed_output_symbols": observed,
                        **score,
                    }
                    per_task.append(row)

    summary = []
    for rate in noise_rates:
        for learner_name, _learner in LEARNERS:
            selected = [
                row for row in per_task
                if row["noise_rate"] == float(rate) and row["learner"] == learner_name
            ]
            by_seed = []
            for seed in seeds:
                rows = [row for row in selected if row["seed"] == seed]
                by_seed.append({
                    "exact_rate_all_tasks": sum(row["exact_rate"] for row in rows) / max(len(rows), 1),
                    "proposal_rate": sum(row["valid"] for row in rows) / max(len(rows), 1),
                    "wrong_accepted_rate": sum(
                        row["valid"] and row["exact_rate"] < 1.0 for row in rows
                    ) / max(len(rows), 1),
                    "exact_rate_among_proposals": (
                        sum(row["exact_rate"] for row in rows if row["valid"])
                        / max(sum(row["valid"] for row in rows), 1)
                    ),
                })
            metric_summary = {}
            for metric in (
                "exact_rate_all_tasks",
                "proposal_rate",
                "wrong_accepted_rate",
                "exact_rate_among_proposals",
            ):
                values = [row[metric] for row in by_seed]
                metric_summary[metric] = {
                    "mean": float(np.mean(values)),
                    "seed_bootstrap_95_ci": _bootstrap_ci(
                        values, 20270211 + int(rate * 10000) + len(metric), bootstrap_replicates
                    ),
                }
            advantage = None
            if learner_name != "prefix_tree":
                clean_deltas = []
                stress_deltas = []
                retention = []
                for seed in seeds:
                    target_stress = [
                        row["exact_rate"] for row in per_task
                        if row["seed"] == seed and row["noise_rate"] == float(rate)
                        and row["learner"] == learner_name
                    ]
                    baseline_stress = [
                        row["exact_rate"] for row in per_task
                        if row["seed"] == seed and row["noise_rate"] == float(rate)
                        and row["learner"] == "prefix_tree"
                    ]
                    target_clean = [
                        row["exact_rate"] for row in per_task
                        if row["seed"] == seed and row["noise_rate"] == 0.0
                        and row["learner"] == learner_name
                    ]
                    baseline_clean = [
                        row["exact_rate"] for row in per_task
                        if row["seed"] == seed and row["noise_rate"] == 0.0
                        and row["learner"] == "prefix_tree"
                    ]
                    clean_delta = (
                        sum(target_clean) / max(len(target_clean), 1)
                        - sum(baseline_clean) / max(len(baseline_clean), 1)
                    )
                    stress_delta = (
                        sum(target_stress) / max(len(target_stress), 1)
                        - sum(baseline_stress) / max(len(baseline_stress), 1)
                    )
                    clean_deltas.append(clean_delta)
                    stress_deltas.append(stress_delta)
                    if clean_delta > 0.0:
                        retention.append(stress_delta / clean_delta)
                advantage = {
                    "comparison_baseline": "prefix_tree",
                    "mean_clean_advantage": float(np.mean(clean_deltas)),
                    "mean_stress_advantage": float(np.mean(stress_deltas)),
                    "positive_clean_advantage_seeds": len(retention),
                    "advantage_retention_mean_on_positive_clean_seeds": (
                        float(np.mean(retention)) if retention else None
                    ),
                    "advantage_retention_seed_bootstrap_95_ci": (
                        _bootstrap_ci(retention, 20270219 + int(rate * 10000), bootstrap_replicates)
                        if len(retention) >= 2 else None
                    ),
                    "gate_floor": 0.80,
                }
            summary.append({
                "noise_rate": float(rate),
                "learner": learner_name,
                "task_count": len(selected),
                "seed_count": len(seeds),
                "advantage_retention": advantage,
                **metric_summary,
            })

    return {
        "protocol": {
            "domain": "random deterministic binary-output Mealy machines",
            "seeds": list(seeds),
            "tasks_per_seed": tasks_per_seed,
            "train_episodes": train_episodes,
            "train_length": train_length,
            "test_sequences_per_task": test_sequences,
            "noise_rates": list(noise_rates),
            "noise_model": "independent Bernoulli flips of observed binary output symbols",
            "learners": [name for name, _ in LEARNERS],
            "bootstrap_unit": "independent seed",
            "bootstrap_replicates": bootstrap_replicates,
            "primary_metrics": [
                "exact_rate_all_tasks", "proposal_rate",
                "wrong_accepted_rate", "exact_rate_among_proposals",
            ],
        },
        "summary": summary,
        "per_task": per_task,
        "scope_warning": (
            "This tests deterministic learners under corrupted demonstrations. "
            "It does not add a noise-aware model or establish G6 robustness. "
            "Abstention is reported separately from accepted-but-wrong models."
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=list(SEEDS))
    parser.add_argument("--tasks-per-seed", type=int, default=20)
    parser.add_argument("--train-episodes", type=int, default=16)
    parser.add_argument("--train-length", type=int, default=8)
    parser.add_argument("--test-sequences", type=int, default=100)
    parser.add_argument("--noise-rates", type=float, nargs="+", default=list(NOISE_RATES))
    parser.add_argument("--bootstrap-replicates", type=int, default=10000)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    payload = run(
        seeds=args.seeds,
        tasks_per_seed=args.tasks_per_seed,
        train_episodes=args.train_episodes,
        train_length=args.train_length,
        test_sequences=args.test_sequences,
        noise_rates=args.noise_rates,
        bootstrap_replicates=args.bootstrap_replicates,
    )
    rendered = json.dumps(payload, indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
