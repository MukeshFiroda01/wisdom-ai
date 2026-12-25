"""Paired G6 robustness test under training-output observation noise.

For each generated machine, the clean and stressed learners receive the same
unique training input sequences. Held-out input sequences are unique and
disjoint from training. Only training output labels are corrupted in stress
conditions; held-out labels remain clean oracle outputs.

The candidate is the NRA state-merging learner; the comparator is the
independently implemented EDSM-inspired Mealy learner. Retention is the
stressed candidate-minus-comparator exact-rate advantage divided by its clean
advantage. This is a synthetic observation-noise test, not broad robustness.
"""
from __future__ import annotations

import argparse
import json
import random
from typing import Sequence

from research.nra_event.benchmark_stateful_sample_efficiency import (
    _random_mealy_machine,
    _score,
)
from research.nra_event.sequence_split import sample_disjoint_sequences
from research.nra_event.stateful_edsm import discover_edsm_mealy
from research.nra_event.stateful_primitives import discover_stateful_primitive

LEARNERS = {
    "nra_state_merging": discover_stateful_primitive,
    "edsm_mealy": discover_edsm_mealy,
}


def _fit_score(learner, episodes, heldout) -> dict:
    model = learner(episodes)
    if model is None:
        return {"valid": False, "exact_rate": 0.0, "defined_rate": 0.0,
                "event_accuracy_on_defined": 0.0, "event_coverage": 0.0}
    return {"valid": True, **_score(model, heldout)}


def _percentile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("percentile requires values")
    position = (len(ordered) - 1) * probability
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def _retention(clean_deltas: list[float], stress_deltas: list[float]) -> float | None:
    denominator = sum(clean_deltas)
    if denominator <= 0:
        return None
    return sum(stress_deltas) / denominator


def _cluster_bootstrap_retention(
    rows_by_seed: dict[int, list[dict]],
    noise_rate: float,
    *,
    repetitions: int,
    rng: random.Random,
) -> dict:
    seeds = sorted(rows_by_seed)
    clean_deltas = [
        row["clean_candidate_exact_rate"] - row["clean_comparator_exact_rate"]
        for seed in seeds for row in rows_by_seed[seed]
    ]
    stress_deltas = [
        row["stress"][str(noise_rate)]["candidate_exact_rate"]
        - row["stress"][str(noise_rate)]["comparator_exact_rate"]
        for seed in seeds for row in rows_by_seed[seed]
    ]
    point = _retention(clean_deltas, stress_deltas)

    draws = []
    for _ in range(repetitions):
        sampled_clean = []
        sampled_stress = []
        sampled_seeds = [rng.choice(seeds) for _ in seeds]
        for seed in sampled_seeds:
            cluster = rows_by_seed[seed]
            for row in (rng.choice(cluster) for _ in range(len(cluster))):
                sampled_clean.append(
                    row["clean_candidate_exact_rate"] - row["clean_comparator_exact_rate"]
                )
                sampled_stress.append(
                    row["stress"][str(noise_rate)]["candidate_exact_rate"]
                    - row["stress"][str(noise_rate)]["comparator_exact_rate"]
                )
        value = _retention(sampled_clean, sampled_stress)
        if value is not None:
            draws.append(value)

    valid_fraction = len(draws) / repetitions
    conditional_interval = (
        [_percentile(draws, 0.025), _percentile(draws, 0.975)]
        if draws else [None, None]
    )
    interval_valid = point is not None and valid_fraction >= 0.95
    interval = conditional_interval if interval_valid else [None, None]
    lower = interval[0]
    if point is None:
        interval_status = "undefined_nonpositive_clean_advantage"
    elif valid_fraction < 0.95:
        interval_status = "insufficient_positive_denominator_bootstrap_fraction"
    else:
        interval_status = "valid"
    passed = interval_valid and lower is not None and lower >= 0.80
    return {
        "clean_advantage_mean": (
            sum(clean_deltas) / len(clean_deltas) if clean_deltas else None
        ),
        "stress_advantage_mean": (
            sum(stress_deltas) / len(stress_deltas) if stress_deltas else None
        ),
        "retention_ratio": point,
        "cluster_bootstrap_95_percentile_interval": interval,
        "conditional_interval_given_positive_clean_advantage": conditional_interval,
        "bootstrap_interval_valid": interval_valid,
        "bootstrap_interval_status": interval_status,
        "bootstrap_repetitions": repetitions,
        "valid_bootstrap_fraction": valid_fraction,
        "positive_clean_advantage": point is not None,
        "retention_floor": 0.80,
        "threshold_pass": passed,
        "bootstrap_unit": "seed clusters, then tasks within sampled seed",
    }


def run_paired_noise_robustness(
    *,
    tasks_per_seed: int = 20,
    seeds: Sequence[int] = tuple(range(20261225, 20261235)),
    state_sizes: Sequence[int] = (4, 8),
    budgets: Sequence[int] = (16, 32, 64),
    train_length: int = 8,
    test_sequences: int = 100,
    noise_rates: Sequence[float] = (0.01, 0.05, 0.10),
    bootstrap_repetitions: int = 10000,
) -> dict:
    if tasks_per_seed < 1 or not seeds or not state_sizes or not budgets:
        raise ValueError("tasks, seeds, state sizes, and budgets must be non-empty")
    if len(set(seeds)) != len(seeds) or len(set(state_sizes)) != len(state_sizes):
        raise ValueError("seeds and state sizes must be unique")
    if len(set(budgets)) != len(budgets) or min(budgets) < 1:
        raise ValueError("budgets must be unique and positive")
    if train_length < 1 or test_sequences < 1 or bootstrap_repetitions < 100:
        raise ValueError("invalid sequence or bootstrap configuration")
    if any(not 0 < rate < 1 for rate in noise_rates):
        raise ValueError("noise rates must be between zero and one")
    capacity = 2 ** train_length
    if max(budgets) + test_sequences > capacity:
        raise ValueError("strict binary split exceeds the finite sequence space")

    all_rows = []
    grouped: dict[tuple[int, int], dict[int, list[dict]]] = {}
    for states in state_sizes:
        for seed in seeds:
            root = random.Random(seed ^ (states << 20) ^ 0x6A09E667)
            seed_rows = []
            for task in range(tasks_per_seed):
                task_seed = root.randrange(2**32)
                machine_rng = random.Random(task_seed)
                data_rng = random.Random(task_seed ^ 0x9E3779B9)
                oracle = _random_mealy_machine(machine_rng, states=states, alphabet=2)
                train_inputs, heldout_inputs = sample_disjoint_sequences(
                    data_rng, train_count=max(budgets), test_count=test_sequences,
                    sequence_length=train_length, alphabet_size=2,
                )
                clean_episodes = [(inputs, oracle(inputs)) for inputs in train_inputs]
                heldout = [(inputs, oracle(inputs)) for inputs in heldout_inputs]
                for budget in budgets:
                    clean_learner_scores = {
                        name: _fit_score(learner, clean_episodes[:budget], heldout)
                        for name, learner in LEARNERS.items()
                    }
                    stress_scores = {}
                    for rate in noise_rates:
                        noise_rng = random.Random(
                            task_seed ^ int(rate * 1_000_000) ^ 0xBB67AE85
                        )
                        noisy_episodes = []
                        for inputs, outputs in clean_episodes[:budget]:
                            corrupted = tuple(
                                output ^ 1 if noise_rng.random() < rate else output
                                for output in outputs
                            )
                            noisy_episodes.append((inputs, corrupted))
                        stress_scores[str(rate)] = {
                            name: _fit_score(learner, noisy_episodes, heldout)
                            for name, learner in LEARNERS.items()
                        }

                    row = {
                        "seed": seed, "task": task, "training_budget": budget,
                        "nominal_states": states,
                        "reachable_states": oracle.reachable_states,
                        "minimal_states": oracle.minimal_states,
                        "train_test_sequence_overlap": 0,
                        "clean_candidate_exact_rate": clean_learner_scores["nra_state_merging"]["exact_rate"],
                        "clean_comparator_exact_rate": clean_learner_scores["edsm_mealy"]["exact_rate"],
                        "clean_candidate_valid": clean_learner_scores["nra_state_merging"]["valid"],
                        "clean_comparator_valid": clean_learner_scores["edsm_mealy"]["valid"],
                        "stress": {
                            rate: {
                                "candidate_exact_rate": scores["nra_state_merging"]["exact_rate"],
                                "comparator_exact_rate": scores["edsm_mealy"]["exact_rate"],
                                "candidate_valid": scores["nra_state_merging"]["valid"],
                                "comparator_valid": scores["edsm_mealy"]["valid"],
                            }
                            for rate, scores in stress_scores.items()
                        },
                    }
                    seed_rows.append(row)
                    all_rows.append(row)
            for budget in budgets:
                grouped[(states, budget)] = grouped.get((states, budget), {})
                grouped[(states, budget)][seed] = [
                    row for row in seed_rows if row["training_budget"] == budget
                ]



    summaries = []
    for (states, budget), rows_by_seed in sorted(grouped.items()):
        for rate in noise_rates:
            summary = _cluster_bootstrap_retention(
                rows_by_seed, rate, repetitions=bootstrap_repetitions,
                rng=random.Random(0x3C6EF372 ^ states ^ budget ^ int(rate * 1_000_000)),
            )
            summaries.append({
                "nominal_states": states,
                "training_budget": budget,
                "training_output_flip_rate": rate,
                **summary,
            })

    return {
        "configuration": {
            "tasks_per_seed": tasks_per_seed,
            "seeds": list(seeds),
            "nominal_state_sizes": list(state_sizes),
            "budgets": list(budgets),
            "training_horizon": train_length,
            "heldout_horizon": train_length,
            "heldout_sequences_per_task": test_sequences,
            "noise_rates": list(noise_rates),
            "noise_definition": "independent binary output-label flips in training observations only",
            "clean_test_labels": True,
            "sequence_split": "unique train and heldout input sequences; zero exact overlap",
            "candidate": "NRA state-merging learner",
            "comparator": "independently implemented EDSM-inspired Mealy learner",
            "primary_metric": "held-out exact sequence rate",
            "retention_formula": "(candidate minus comparator stress advantage) / (candidate minus comparator clean advantage)",
            "bootstrap": "hierarchical paired resamples: seed clusters, then tasks within seed",
            "acceptance": "positive clean advantage and lower 95% percentile CI >= 0.80",
        },
        "summaries": summaries,
        "runs": all_rows,
        "scope": "synthetic binary-output deterministic Mealy machines; training observation-noise robustness only",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks-per-seed", type=int, default=20)
    parser.add_argument("--seeds", type=int, nargs="+", default=list(range(20261225, 20261235)))
    parser.add_argument("--state-sizes", type=int, nargs="+", default=[4, 8])
    parser.add_argument("--budgets", type=int, nargs="+", default=[16, 32, 64])
    parser.add_argument("--train-length", type=int, default=8)
    parser.add_argument("--test-sequences", type=int, default=100)
    parser.add_argument("--bootstrap-repetitions", type=int, default=10000)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    payload = json.dumps(run_paired_noise_robustness(
        tasks_per_seed=args.tasks_per_seed, seeds=args.seeds,
        state_sizes=args.state_sizes, budgets=args.budgets,
        train_length=args.train_length, test_sequences=args.test_sequences,
        bootstrap_repetitions=args.bootstrap_repetitions,
    ), indent=2)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
