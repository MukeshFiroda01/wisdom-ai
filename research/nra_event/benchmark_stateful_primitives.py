"""Benchmark finite-state primitive discovery on synthetic event machines."""
from __future__ import annotations

import argparse
import random
from time import perf_counter

from research.nra_event.stateful_primitives import discover_stateful_primitive


def _target(events: tuple[int, ...], states: int, salt: int) -> tuple[int, ...]:
    state = 0
    outputs = []
    for event in events:
        state = (state + event + 1) % states
        outputs.append((state + salt) % 2)
    return tuple(outputs)


def run(tasks: int = 30, train_sequences: int = 64, sequence_length: int = 6) -> dict:
    rng = random.Random(20261217)
    exact_tasks = exact_heldout = heldout_total = total_states = 0
    elapsed = 0.0
    for task in range(tasks):
        states, salt = 2 + task % 4, task % 2
        training = []
        for _ in range(train_sequences):
            events = tuple(rng.randrange(2) for _ in range(sequence_length))
            training.append((events, _target(events, states, salt)))
        start = perf_counter()
        machine = discover_stateful_primitive(training)
        elapsed += perf_counter() - start
        if machine is None:
            continue
        total_states += machine.state_count
        exact = True
        for _ in range(32):
            events = tuple(rng.randrange(2) for _ in range(sequence_length + 4))
            expected = _target(events, states, salt)
            heldout_total += 1
            if machine.apply(events) == expected:
                exact_heldout += 1
            else:
                exact = False
        if exact:
            exact_tasks += 1
    return {
        "tasks": tasks,
        "exact_tasks": exact_tasks,
        "mean_inferred_states": round(total_states / max(tasks, 1), 3),
        "heldout_sequences_exact": exact_heldout,
        "heldout_sequences_total": heldout_total,
        "heldout_exact_rate": round(exact_heldout / max(heldout_total, 1), 4),
        "total_discovery_seconds": round(elapsed, 6),
        "scope": "synthetic deterministic modular event machines only",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=30)
    parser.add_argument("--train-sequences", type=int, default=64)
    parser.add_argument("--sequence-length", type=int, default=6)
    args = parser.parse_args()
    print(run(args.tasks, args.train_sequences, args.sequence_length))


if __name__ == "__main__":
    main()
