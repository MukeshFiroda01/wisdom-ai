"""G4 candidate domain: finite-state composition under matched episode budgets.

Component learning receives intermediate-symbol traces; direct learners receive
only end-to-end traces. Total training episodes and event symbols are matched
exactly per seed. This is a synthetic finite-state transfer study, not an
information-equivalent comparison and not a G4 gate pass by itself.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from pathlib import Path
from typing import Sequence

import numpy as np

from research.nra_event.stateful_composition import compose_stateful_primitives
from research.nra_event.stateful_edsm import discover_edsm_mealy
from research.nra_event.stateful_primitives import StatefulPrimitive, discover_stateful_primitive

DEFAULT_SEEDS = tuple(range(20280201, 20280231))
COMPONENTS_PER_SIDE = 4
COMPONENT_EPISODES = 64
TRAIN_LENGTH = 8
HELDOUT_PER_PAIR = 100
HELDOUT_LENGTH = 12
BOOTSTRAP_REPLICATES = 10_000


def _machine(rng: random.Random, states: int = 3) -> StatefulPrimitive:
    rows = []
    for _ in range(states):
        rows.append({
            symbol: (rng.randrange(2), rng.randrange(states))
            for symbol in range(2)
        })
    return StatefulPrimitive(tuple(rows), 0, 0)


def _trace(machine, rng: random.Random, length: int):
    events = tuple(rng.randrange(2) for _ in range(length))
    outputs = machine.apply(events)
    if outputs is None:
        raise AssertionError("generated truth machine must be complete")
    return events, outputs


def _score(machine, heldout) -> dict:
    exact = defined = 0
    for events, expected in heldout:
        actual = machine.apply(events)
        defined += int(actual is not None)
        exact += int(actual == expected)
    total = len(heldout)
    return {
        "exact_sequences": exact,
        "total_sequences": total,
        "exact_rate": exact / total,
        "defined_sequences": defined,
        "defined_rate": defined / total,
        "task_exact": exact == total,
    }


def _seed_run(
    seed: int,
    components_per_side: int = COMPONENTS_PER_SIDE,
    component_episodes: int = COMPONENT_EPISODES,
    train_length: int = TRAIN_LENGTH,
    heldout_per_pair: int = HELDOUT_PER_PAIR,
    heldout_length: int = HELDOUT_LENGTH,
) -> dict:
    if components_per_side < 2 or component_episodes < 8:
        raise ValueError("need at least two components per side and eight component episodes")
    total_component_episodes = 2 * components_per_side * component_episodes
    direct_episodes_per_pair, remainder = divmod(
        total_component_episodes, components_per_side ** 2
    )
    if remainder:
        raise ValueError("component episode budget must divide evenly across composed tasks")

    root = random.Random(seed)
    machine_rng = random.Random(root.randrange(2**32))
    data_rng = random.Random(root.randrange(2**32))
    first_truth = [_machine(machine_rng) for _ in range(components_per_side)]
    second_truth = [_machine(machine_rng) for _ in range(components_per_side)]

    component_build_ms = 0.0
    learned_first = []
    learned_second = []
    for machine in first_truth:
        traces = [_trace(machine, data_rng, train_length) for _ in range(component_episodes)]
        started = time.perf_counter()
        learned = discover_stateful_primitive(traces)
        component_build_ms += (time.perf_counter() - started) * 1000.0
        if learned is None:
            raise AssertionError("first-component learner rejected consistent deterministic traces")
        learned_first.append(learned)
    for machine in second_truth:
        traces = [_trace(machine, data_rng, train_length) for _ in range(component_episodes)]
        started = time.perf_counter()
        learned = discover_stateful_primitive(traces)
        component_build_ms += (time.perf_counter() - started) * 1000.0
        if learned is None:
            raise AssertionError("second-component learner rejected consistent deterministic traces")
        learned_second.append(learned)

    compositional_rows = []
    direct_rpni_rows = []
    direct_edsm_rows = []
    composition_build_ms = 0.0
    direct_rpni_build_ms = 0.0
    direct_edsm_build_ms = 0.0
    heldout_total = 0
    for i, first in enumerate(first_truth):
        for j, second in enumerate(second_truth):
            truth = compose_stateful_primitives(first, second)
            heldout = [_trace(truth, data_rng, heldout_length) for _ in range(heldout_per_pair)]
            heldout_total += len(heldout)

            started = time.perf_counter()
            composed = compose_stateful_primitives(learned_first[i], learned_second[j])
            composition_build_ms += (time.perf_counter() - started) * 1000.0
            compositional_rows.append(_score(composed, heldout))

            direct_training = [
                _trace(truth, data_rng, train_length)
                for _ in range(direct_episodes_per_pair)
            ]
            started = time.perf_counter()
            direct_rpni = discover_stateful_primitive(direct_training)
            direct_rpni_build_ms += (time.perf_counter() - started) * 1000.0
            direct_rpni_rows.append(
                _score(direct_rpni, heldout) if direct_rpni is not None else {
                    "exact_sequences": 0, "total_sequences": len(heldout),
                    "exact_rate": 0.0, "defined_sequences": 0,
                    "defined_rate": 0.0, "task_exact": False,
                }
            )

            started = time.perf_counter()
            direct_edsm = discover_edsm_mealy(direct_training)
            direct_edsm_build_ms += (time.perf_counter() - started) * 1000.0
            direct_edsm_rows.append(
                _score(direct_edsm, heldout) if direct_edsm is not None else {
                    "exact_sequences": 0, "total_sequences": len(heldout),
                    "exact_rate": 0.0, "defined_sequences": 0,
                    "defined_rate": 0.0, "task_exact": False,
                }
            )

    def aggregate(rows):
        return {
            "composed_tasks": len(rows),
            "heldout_sequences": sum(row["total_sequences"] for row in rows),
            "mean_exact_sequence_rate": statistics.mean(row["exact_rate"] for row in rows),
            "mean_defined_rate": statistics.mean(row["defined_rate"] for row in rows),
            "exact_composed_tasks": sum(row["task_exact"] for row in rows),
            "exact_composed_task_rate": statistics.mean(float(row["task_exact"]) for row in rows),
        }

    compositional_setup = component_build_ms + composition_build_ms
    return {
        "seed": seed,
        "configuration": {
            "components_per_side": components_per_side,
            "composed_tasks": components_per_side ** 2,
            "component_episodes_each": component_episodes,
            "direct_episodes_each_composed_task": direct_episodes_per_pair,
            "training_episodes_total_both_routes": total_component_episodes,
            "training_event_symbols_total_both_routes": total_component_episodes * train_length,
            "train_sequence_length": train_length,
            "heldout_sequences_per_task": heldout_per_pair,
            "heldout_sequence_length": heldout_length,
            "heldout_sequences_total": heldout_total,
            "intermediate_supervision": "component route receives intermediate outputs; direct route receives only final outputs",
        },
        "compositional_reuse": {
            **aggregate(compositional_rows),
            "component_learning_wall_ms": component_build_ms,
            "composition_wall_ms": composition_build_ms,
            "setup_wall_ms": compositional_setup,
        },
        "direct_rpni": {
            **aggregate(direct_rpni_rows),
            "learning_wall_ms": direct_rpni_build_ms,
            "setup_wall_ms": direct_rpni_build_ms,
        },
        "direct_edsm": {
            **aggregate(direct_edsm_rows),
            "learning_wall_ms": direct_edsm_build_ms,
            "setup_wall_ms": direct_edsm_build_ms,
        },
    }


def summarize(rows: Sequence[dict], bootstrap_replicates: int = BOOTSTRAP_REPLICATES) -> dict:
    if len(rows) < 2 or bootstrap_replicates < 1000:
        raise ValueError("at least two seeds and 1000 bootstrap replicates are required")
    methods = ("compositional_reuse", "direct_rpni", "direct_edsm")
    rng = np.random.default_rng(20281224)
    indices = rng.integers(0, len(rows), size=(bootstrap_replicates, len(rows)))
    summary = {}
    for method in methods:
        exact = np.asarray([row[method]["mean_exact_sequence_rate"] for row in rows], dtype=float)
        task_exact = np.asarray([row[method]["exact_composed_task_rate"] for row in rows], dtype=float)
        draws = exact[indices].mean(axis=1)
        task_draws = task_exact[indices].mean(axis=1)
        summary[method] = {
            "mean_exact_sequence_rate": float(exact.mean()),
            "seed_bootstrap_95_ci": [float(x) for x in np.quantile(draws, [0.025, 0.975])],
            "mean_exact_composed_task_rate": float(task_exact.mean()),
            "exact_composed_task_seed_bootstrap_95_ci": [
                float(x) for x in np.quantile(task_draws, [0.025, 0.975])
            ],
            "median_setup_wall_ms": float(statistics.median(
                row[method]["setup_wall_ms"] for row in rows
            )),
        }
    return {
        "seed_count": len(rows),
        "training_episodes_per_seed_per_route": rows[0]["configuration"]["training_episodes_total_both_routes"],
        "training_event_symbols_per_seed_per_route": rows[0]["configuration"]["training_event_symbols_total_both_routes"],
        "heldout_sequences_per_seed": rows[0]["configuration"]["heldout_sequences_total"],
        "methods": summary,
        "scope_warning": (
            "Synthetic deterministic binary Mealy machines. Equal total episode and event-symbol budgets, "
            "but not information-equivalent labels: the compositional route receives intermediate-symbol "
            "supervision. This is one candidate independent algorithmic domain; it cannot alone satisfy "
            "the three-domain G4 floor."
        ),
    }


def run_many(seeds: Sequence[int] = DEFAULT_SEEDS) -> dict:
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        raise ValueError("at least two unique seeds are required")
    rows = [_seed_run(seed) for seed in seeds]
    return {
        "protocol": {
            "seeds": list(seeds),
            "independent_seed_count": len(seeds),
            "components_per_side": COMPONENTS_PER_SIDE,
            "training_episodes_total_per_route_per_seed": 2 * COMPONENTS_PER_SIDE * COMPONENT_EPISODES,
            "heldout_compositions_per_seed": COMPONENTS_PER_SIDE ** 2,
            "heldout_sequences_per_composition": HELDOUT_PER_PAIR,
            "direct_comparator_1": "same RPNI-style state-merging learner trained directly on composed traces",
            "direct_comparator_2": "independent EDSM-inspired Mealy state-merging learner trained directly on composed traces",
            "bootstrap_unit": "independent seed",
            "bootstrap_replicates": BOOTSTRAP_REPLICATES,
        },
        "summary": summarize(rows),
        "per_seed": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=list(DEFAULT_SEEDS))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(run_many(tuple(args.seeds)), indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
