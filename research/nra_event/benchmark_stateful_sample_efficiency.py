"""Compare stateful discovery with prefix-tree memorization across sample budgets.

Two generator families are used:
- modular: compact arithmetic state updates;
- random_mealy: independently sampled transition/output tables.

Every learner receives identical nested episodes and is scored on the same
held-out sequences. The default held-out horizon matches the training horizon;
a longer-horizon run is an explicitly separate extrapolation experiment.
The generator supplies labels for scoring but is not itself a learned baseline.
"""
from __future__ import annotations

import argparse
import json
import random
from statistics import median
from time import perf_counter
from typing import Sequence

from research.nra_event.stateful_primitives import discover_stateful_primitive
from research.nra_event.stateful_edsm import discover_edsm_mealy
from research.nra_event.sequence_split import sample_disjoint_sequences

Trace = tuple[tuple[int, ...], tuple[int, ...]]


class PrefixTree:
    """No-merging memorization baseline for reset-to-reset traces."""

    def __init__(self, traces: Sequence[Trace]) -> None:
        self.edges: list[dict[int, tuple[int, int]]] = [{}]
        for events, outputs in traces:
            node = 0
            for event, output in zip(events, outputs):
                edge = self.edges[node].get(event)
                if edge is None:
                    target = len(self.edges)
                    self.edges.append({})
                    self.edges[node][event] = (output, target)
                    node = target
                else:
                    old_output, target = edge
                    if old_output != output:
                        raise ValueError("contradictory training traces")
                    node = target

    @property
    def state_count(self) -> int:
        return len(self.edges)

    def apply(self, events: Sequence[int]) -> tuple[int, ...] | None:
        node = 0
        outputs = []
        for event in events:
            edge = self.edges[node].get(event)
            if edge is None:
                return None
            output, node = edge
            outputs.append(output)
        return tuple(outputs)


class _MealySpec:
    """Reachable, minimized deterministic Mealy machine used by the benchmark."""

    def __init__(self, transitions, outputs, nominal_states: int) -> None:
        self.transitions = transitions
        self.outputs = outputs
        self.nominal_states = nominal_states

    @property
    def reachable_states(self) -> int:
        return len(self.transitions)

    @property
    def minimal_states(self) -> int:
        return len(self.transitions)

    def __call__(self, events: Sequence[int]) -> tuple[int, ...]:
        state = 0
        result = []
        for event in events:
            result.append(self.outputs[state][event])
            state = self.transitions[state][event]
        return tuple(result)


def _reachable_minimal_mealy(transitions, outputs, nominal_states: int) -> _MealySpec:
    """Prune unreachable states, then quotient behaviorally equivalent states."""
    alphabet = len(transitions[0])
    reachable = []
    seen = {0}
    queue = [0]
    for state in queue:
        reachable.append(state)
        for symbol in range(alphabet):
            target = transitions[state][symbol]
            if target not in seen:
                seen.add(target)
                queue.append(target)

    remap = {old: new for new, old in enumerate(reachable)}
    trans = [[remap[transitions[s][a]] for a in range(alphabet)] for s in reachable]
    outs = [[outputs[s][a] for a in range(alphabet)] for s in reachable]

    # Partition refinement for Mealy equivalence: output vectors initialize
    # blocks; successor-block vectors refine them until stable.
    signatures = [(tuple(row),) for row in outs]
    def assign(signatures):
        ids = {}
        return [ids.setdefault(sig, len(ids)) for sig in signatures]
    blocks = assign(signatures)
    while True:
        signatures = [
            (tuple(outs[s]), tuple(blocks[trans[s][a]] for a in range(alphabet)))
            for s in range(len(trans))
        ]
        refined = assign(signatures)
        if refined == blocks:
            break
        blocks = refined

    representatives = {}
    for state, block in enumerate(blocks):
        representatives.setdefault(block, state)
    block_ids = {blocks[0]: 0}
    ordered = [blocks[0]]
    for block in blocks:
        if block not in block_ids:
            block_ids[block] = len(ordered)
            ordered.append(block)
    minimal_trans = []
    minimal_outs = []
    for block in ordered:
        state = representatives[block]
        minimal_trans.append([block_ids[blocks[trans[state][a]]] for a in range(alphabet)])
        minimal_outs.append(list(outs[state]))
    return _MealySpec(minimal_trans, minimal_outs, nominal_states)


def _task_random_streams(seed: int) -> tuple[random.Random, random.Random]:
    """Keep generated machines independent from comparable episode inputs."""
    return random.Random(seed), random.Random(seed ^ 0x9E3779B9)


def _modular_machine(rng: random.Random) -> _MealySpec:
    states = rng.randrange(2, 7)
    steps = (rng.randrange(1, states), rng.randrange(1, states))
    output_map = [rng.randrange(2) for _ in range(states)]
    output_map[0], output_map[-1] = 0, 1
    transitions = [[(state + steps[a]) % states for a in range(2)] for state in range(states)]
    outputs = [[output_map[transitions[state][a]] for a in range(2)] for state in range(states)]
    return _reachable_minimal_mealy(transitions, outputs, states)


def _random_mealy_machine(
    rng: random.Random, states: int = 4, alphabet: int = 2
) -> _MealySpec:
    if states < 1 or alphabet < 1:
        raise ValueError("states and alphabet must be positive")
    transitions = [[rng.randrange(states) for _ in range(alphabet)] for _ in range(states)]
    outputs = [[rng.randrange(2) for _ in range(alphabet)] for _ in range(states)]
    return _reachable_minimal_mealy(transitions, outputs, states)


def _score(model, heldout: Sequence[tuple[tuple[int, ...], tuple[int, ...]]]) -> dict:
    exact = defined = events_correct = defined_events = event_total = 0
    for inputs, expected in heldout:
        actual = model.apply(inputs)
        event_total += len(expected)
        if actual is None:
            continue
        defined += 1
        defined_events += len(expected)
        events_correct += sum(a == b for a, b in zip(actual, expected))
        exact += actual == expected
    return {
        "exact_rate": exact / max(len(heldout), 1),
        "defined_rate": defined / max(len(heldout), 1),
        "event_accuracy_on_defined": events_correct / max(defined_events, 1),
        "event_coverage": events_correct / max(event_total, 1),
    }

def _model_bytes(model) -> int:
    rows = []
    for row in model.edges if isinstance(model, PrefixTree) else model.transitions:
        rows.append(
            {str(symbol): list(transition) for symbol, transition in sorted(row.items())}
        )
    return len(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode())


def run(
    tasks: int = 30,
    budgets: tuple[int, ...] = (4, 8, 16, 32, 64, 128),
    train_length: int = 8,
    test_sequences: int = 100,
    test_length: int | None = None,
    seed: int = 20261217,
    random_mealy_states: int = 4,
    disjoint_sequences: bool = False,
) -> dict:
    if tasks < 1 or not budgets or any(budget < 1 for budget in budgets):
        raise ValueError("tasks and all budgets must be positive")
    if train_length < 1 or test_sequences < 1:
        raise ValueError("train_length and test_sequences must be positive")
    if random_mealy_states < 1:
        raise ValueError("random_mealy_states must be positive")
    # Same-horizon evaluation is the fair default for a prefix-tree baseline.
    # Set test_length > train_length only for a separately labelled extrapolation run.
    if test_length is None:
        test_length = train_length
    if test_length < 1:
        raise ValueError("test_length must be positive")
    root_rng = random.Random(seed)
    results = []
    for family in ("modular", "random_mealy"):
        for task in range(tasks):
            task_seed = root_rng.randrange(2**32)
            machine_rng, data_rng = _task_random_streams(task_seed)
            oracle = (
                _modular_machine(machine_rng)
                if family == "modular"
                else _random_mealy_machine(machine_rng, states=random_mealy_states)
            )
            machine_meta = {
                "nominal_states": oracle.nominal_states,
                "reachable_states": oracle.reachable_states,
                "minimal_states": oracle.minimal_states,
            }
            if disjoint_sequences:
                if test_length != train_length:
                    raise ValueError(
                        "strict disjoint sequence mode requires equal train/test horizons"
                    )
                train_inputs, heldout_inputs = sample_disjoint_sequences(
                    data_rng,
                    train_count=max(budgets),
                    test_count=test_sequences,
                    sequence_length=train_length,
                    alphabet_size=2,
                )
            else:
                train_inputs = [
                    tuple(data_rng.randrange(2) for _ in range(train_length))
                    for _ in range(max(budgets))
                ]
                heldout_inputs = [
                    tuple(data_rng.randrange(2) for _ in range(test_length))
                    for _ in range(test_sequences)
                ]
            episodes = [(inputs, oracle(inputs)) for inputs in train_inputs]
            heldout = [(inputs, oracle(inputs)) for inputs in heldout_inputs]
            sequence_overlap_count = len(
                set(train_inputs).intersection(heldout_inputs)
            )

            for budget in budgets:
                training = episodes[:budget]
                for learner_name, learner in (
                    ("prefix_tree", PrefixTree),
                    ("state_merging", discover_stateful_primitive),
                    ("edsm_mealy", discover_edsm_mealy),
                ):
                    start = perf_counter()
                    model = learner(training)
                    build_seconds = perf_counter() - start
                    if model is None:
                        results.append({
                            "family": family, "task": task, "budget": budget,
                            "learner": learner_name, "valid": False,
                            "train_test_sequence_overlap_count": sequence_overlap_count,
                            **machine_meta,
                        })
                        continue
                    start = perf_counter()
                    score = _score(model, heldout)
                    prediction_seconds = perf_counter() - start
                    results.append({
                        "family": family,
                        "task": task,
                        "budget": budget,
                        "learner": learner_name,
                        **machine_meta,
                        "valid": True,
                        "states": model.state_count,
                        "serialized_bytes": _model_bytes(model),
                        "build_seconds": build_seconds,
                        "heldout_prediction_seconds": prediction_seconds,
                        "train_test_sequence_overlap_count": sequence_overlap_count,
                        **score,
                    })

    summary = []
    for family in ("modular", "random_mealy"):
        for budget in budgets:
            for learner in ("prefix_tree", "state_merging", "edsm_mealy"):
                rows = [
                    row for row in results
                    if row.get("family") == family
                    and row.get("budget") == budget
                    and row.get("learner") == learner
                    and row.get("valid")
                ]
                task_overlap = {
                    row["task"]: row["train_test_sequence_overlap_count"]
                    for row in results
                    if row.get("family") == family and row.get("budget") == budget
                }
                overlap_values = list(task_overlap.values())
                summary.append({
                    "family": family,
                    "budget": budget,
                    "learner": learner,
                    "valid_tasks": len(rows),
                    "tasks_with_train_test_sequence_overlap": sum(value > 0 for value in overlap_values),
                    "mean_train_test_sequence_overlap_per_task": (
                        sum(overlap_values) / len(overlap_values) if overlap_values else None
                    ),
                    "median_exact_rate": median([r["exact_rate"] for r in rows]) if rows else None,
                    "median_defined_rate": median([r["defined_rate"] for r in rows]) if rows else None,
                    "median_event_accuracy_on_defined": median([r["event_accuracy_on_defined"] for r in rows]) if rows else None,
                    "median_event_coverage": median([r["event_coverage"] for r in rows]) if rows else None,
                    "median_states": median([r["states"] for r in rows]) if rows else None,
                    "median_generator_nominal_states": median([r["nominal_states"] for r in rows]) if rows else None,
                    "median_generator_reachable_states": median([r["reachable_states"] for r in rows]) if rows else None,
                    "median_generator_minimal_states": median([r["minimal_states"] for r in rows]) if rows else None,
                    "median_serialized_bytes": median([r["serialized_bytes"] for r in rows]) if rows else None,
                    "median_build_ms": 1000 * median([r["build_seconds"] for r in rows]) if rows else None,
                    "median_predict_ms": 1000 * median([r["heldout_prediction_seconds"] for r in rows]) if rows else None,
                })
    return {
        "configuration": {
            "tasks_per_family": tasks,
            "budgets": list(budgets),
            "train_episode_length": train_length,
            "heldout_sequences_per_task": test_sequences,
            "heldout_sequence_length": test_length,
            "evaluation_regime": "same_horizon" if test_length == train_length else ("extrapolation" if test_length > train_length else "shorter_horizon"),
            "oracle_role": "generator labels used only for scoring; no oracle learner timing or model-size comparison",
            "state_counts": "per task: nominal, reachable, and minimized states; learners are scored against the minimized equivalent machine",
            "seed": seed,
            "random_mealy_nominal_states": random_mealy_states,
            "random_streams": "machine generation and episode inputs use independent deterministic streams",
            "sequence_split_protocol": (
                "strict_unique_disjoint" if disjoint_sequences else "iid_with_replacement"
            ),
            "train_test_sequence_overlap_reporting": (
                "zero by construction" if disjoint_sequences
                else "reported per task and summarized by family, budget, and learner"
            ),
            "finite_sequence_space_capacity": 2 ** train_length if test_length == train_length else None,
        },
        "summary": summary,
        "scope": "synthetic deterministic Mealy machines; not a general intelligence benchmark",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=30)
    parser.add_argument("--seed", type=int, default=20261217)
    parser.add_argument("--train-length", type=int, default=8)
    parser.add_argument("--test-length", type=int, default=None)
    parser.add_argument("--random-mealy-states", type=int, default=4)
    parser.add_argument("--budgets", type=int, nargs="+", default=[4, 8, 16, 32, 64, 128])
    parser.add_argument("--test-sequences", type=int, default=100)
    parser.add_argument(
        "--disjoint-sequences", action="store_true",
        help="Use unique train/test sequences with zero overlap; requires equal horizons and enough binary sequences.",
    )
    args = parser.parse_args()
    print(json.dumps(run(
        tasks=args.tasks, budgets=tuple(args.budgets), seed=args.seed,
        train_length=args.train_length, test_length=args.test_length,
        test_sequences=args.test_sequences,
        random_mealy_states=args.random_mealy_states,
        disjoint_sequences=args.disjoint_sequences,
    ), indent=2))


if __name__ == "__main__":
    main()
