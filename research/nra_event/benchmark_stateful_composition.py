"""Measure reuse from learning component transducers before composition.

The compositional route receives intermediate-symbol supervision for each
component and reuses learned components across a Cartesian product of tasks.
The direct route receives only end-to-end traces for each composed task.
These supervision budgets are intentionally reported separately; they are
not information-equivalent.
"""
from __future__ import annotations

import argparse
import json
import random
from statistics import median
from time import perf_counter

from research.nra_event.stateful_composition import compose_stateful_primitives
from research.nra_event.stateful_primitives import StatefulPrimitive, discover_stateful_primitive


def _machine(rng: random.Random, states: int = 3) -> StatefulPrimitive:
    rows = []
    for _ in range(states):
        rows.append({
            symbol: (rng.randrange(2), rng.randrange(states))
            for symbol in range(2)
        })
    return StatefulPrimitive(tuple(rows), 0, 0)


def _run(machine: StatefulPrimitive, events: tuple[int, ...]) -> tuple[int, ...]:
    result = machine.apply(events)
    if result is None:
        raise AssertionError("Generated complete machine had an undefined edge")
    return result


def _traces(machine, rng, count: int, length: int):
    traces = []
    for _ in range(count):
        events = tuple(rng.randrange(2) for _ in range(length))
        traces.append((events, _run(machine, events)))
    return traces


def _score(machine, heldout):
    exact = 0
    defined = 0
    for events, expected in heldout:
        actual = machine.apply(events)
        if actual is not None:
            defined += 1
            exact += actual == expected
    return exact / max(len(heldout), 1), defined / max(len(heldout), 1)


def run(
    components_per_side: int = 4,
    train_episodes: int = 64,
    train_length: int = 8,
    heldout_per_pair: int = 100,
    heldout_length: int = 12,
    seed: int = 20261218,
) -> dict:
    rng = random.Random(seed)
    first_truth = [_machine(rng) for _ in range(components_per_side)]
    second_truth = [_machine(rng) for _ in range(components_per_side)]

    first_data = [_traces(m, rng, train_episodes, train_length) for m in first_truth]
    second_data = [_traces(m, rng, train_episodes, train_length) for m in second_truth]

    learned_first = []
    learned_second = []
    component_build_seconds = 0.0
    for dataset in first_data:
        start = perf_counter()
        learned = discover_stateful_primitive(dataset)
        component_build_seconds += perf_counter() - start
        if learned is None:
            raise AssertionError("First-component learner rejected consistent traces")
        learned_first.append(learned)
    for dataset in second_data:
        start = perf_counter()
        learned = discover_stateful_primitive(dataset)
        component_build_seconds += perf_counter() - start
        if learned is None:
            raise AssertionError("Second-component learner rejected consistent traces")
        learned_second.append(learned)

    composition_scores = []
    direct_scores = []
    composition_build_seconds = 0.0
    direct_build_seconds = 0.0
    for i, first in enumerate(first_truth):
        for j, second in enumerate(second_truth):
            composed_truth = compose_stateful_primitives(first, second)
            heldout = []
            for _ in range(heldout_per_pair):
                events = tuple(rng.randrange(2) for _ in range(heldout_length))
                expected = _run(composed_truth, events)
                heldout.append((events, expected))

            start = perf_counter()
            composed = compose_stateful_primitives(learned_first[i], learned_second[j])
            composition_build_seconds += perf_counter() - start
            comp_exact, comp_defined = _score(composed, heldout)
            composition_scores.append((comp_exact, comp_defined, composed.state_count))

            direct_training = []
            for _ in range(train_episodes):
                events = tuple(rng.randrange(2) for _ in range(train_length))
                intermediate = _run(first, events)
                outputs = _run(second, intermediate)
                direct_training.append((events, outputs))
            start = perf_counter()
            direct = discover_stateful_primitive(direct_training)
            direct_build_seconds += perf_counter() - start
            if direct is None:
                direct_scores.append((0.0, 0.0, None))
            else:
                exact, defined = _score(direct, heldout)
                direct_scores.append((exact, defined, direct.state_count))

    def summarize(rows):
        return {
            "median_exact_rate": median([r[0] for r in rows]),
            "median_defined_rate": median([r[1] for r in rows]),
            "median_states": median([r[2] for r in rows if r[2] is not None])
            if any(r[2] is not None for r in rows) else None,
        }

    return {
        "configuration": {
            "components_per_side": components_per_side,
            "composed_tasks": components_per_side ** 2,
            "component_training_episodes_each": train_episodes,
            "direct_training_episodes_each_composed_task": train_episodes,
            "train_episode_length": train_length,
            "heldout_sequences_per_composed_task": heldout_per_pair,
            "heldout_sequence_length": heldout_length,
            "seed": seed,
        },
        "compositional_reuse": {
            **summarize(composition_scores),
            "component_learning_seconds_total": component_build_seconds,
            "composition_seconds_total": composition_build_seconds,
            "component_training_episodes_total": 2 * components_per_side * train_episodes,
            "intermediate_supervision": True,
        },
        "direct_learning": {
            **summarize(direct_scores),
            "learning_seconds_total": direct_build_seconds,
            "training_episodes_total": components_per_side ** 2 * train_episodes,
            "intermediate_supervision": False,
        },
        "caveat": (
            "Synthetic deterministic Mealy machines. The compositional route "
            "gets intermediate-symbol supervision and reuses components; "
            "episode counts are not information-equivalent. This tests "
            "cross-task reuse, not a fair equal-information accuracy contest."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--components-per-side", type=int, default=4)
    parser.add_argument("--train-episodes", type=int, default=64)
    parser.add_argument("--seed", type=int, default=20261218)
    args = parser.parse_args()
    print(json.dumps(run(
        components_per_side=args.components_per_side,
        train_episodes=args.train_episodes,
        seed=args.seed,
    ), indent=2))


if __name__ == "__main__":
    main()
