"""Infer compact deterministic state machines from event/output traces.

This is a small Mealy-machine learner, not a general cognitive architecture.
It builds a prefix-tree transducer from demonstrations and applies a
red/blue, RPNI-style state-merging procedure. Unseen transitions remain
undefined rather than being guessed.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

Trace = tuple[Sequence[int], Sequence[int]]
Transition = tuple[int, int]


def _integer_sequence(value: object) -> bool:
    return (
        isinstance(value, Sequence)
        and not isinstance(value, (str, bytes, bytearray))
        and all(isinstance(item, int) and not isinstance(item, bool) for item in value)
    )


@dataclass(frozen=True)
class StatefulPrimitive:
    """A deterministic finite-state transducer with an implicit reset state."""

    transitions: tuple[dict[int, tuple[int, int]], ...]
    initial_state: int
    training_traces: int

    @property
    def state_count(self) -> int:
        return len(self.transitions)

    def apply(self, events: Sequence[int]) -> tuple[int, ...] | None:
        if not _integer_sequence(events):
            return None
        if not 0 <= self.initial_state < len(self.transitions):
            return None
        state = self.initial_state
        outputs: list[int] = []
        for event in events:
            transition = self.transitions[state].get(event)
            if transition is None:
                return None
            output, state = transition
            if not 0 <= state < len(self.transitions):
                return None
            outputs.append(output)
        return tuple(outputs)


class _Partition:
    """Transactional state merging over a prefix-tree transducer."""

    def __init__(self, edges: list[dict[int, Transition]]) -> None:
        self.parent = list(range(len(edges)))
        self.edges = [dict(row) for row in edges]

    def clone(self) -> _Partition:
        other = object.__new__(_Partition)
        other.parent = self.parent.copy()
        other.edges = [dict(row) for row in self.edges]
        return other

    def find(self, node: int) -> int:
        while self.parent[node] != node:
            self.parent[node] = self.parent[self.parent[node]]
            node = self.parent[node]
        return node

    def merge(self, first: int, second: int) -> bool:
        return self._merge(first, second, set())

    def _merge(
        self, first: int, second: int, visiting: set[tuple[int, int]]
    ) -> bool:
        a, b = self.find(first), self.find(second)
        if a == b:
            return True
        pair = (min(a, b), max(a, b))
        if pair in visiting:
            return True
        visiting.add(pair)
        if b < a:
            a, b = b, a
        left, right = self.edges[a], self.edges[b]
        for symbol in sorted(left.keys() & right.keys()):
            left_output, left_target = left[symbol]
            right_output, right_target = right[symbol]
            if left_output != right_output:
                return False
            if not self._merge(left_target, right_target, visiting):
                return False
        merged = dict(left)
        for symbol, transition in right.items():
            if symbol not in merged:
                merged[symbol] = transition
        self.parent[b] = a
        self.edges[a] = merged
        self.edges[b] = {}
        return True


def discover_stateful_primitive(
    examples: Sequence[Trace],
) -> StatefulPrimitive | None:
    """Infer a deterministic transducer from reset-to-reset event traces.

    Each example is an independent episode starting from the same hidden
    initial state. Every input event must have exactly one observed output.
    State merging is greedy and data-driven; unseen transitions remain
    undefined and cause apply() to return None.
    """
    if (
        not isinstance(examples, Sequence)
        or isinstance(examples, (str, bytes, bytearray))
        or len(examples) == 0
    ):
        return None

    edges: list[dict[int, Transition]] = [{}]
    trace_count = 0
    for example in examples:
        if not isinstance(example, (tuple, list)) or len(example) != 2:
            return None
        raw_events, raw_outputs = example
        if not _integer_sequence(raw_events) or not _integer_sequence(raw_outputs):
            return None
        events, outputs = tuple(raw_events), tuple(raw_outputs)
        if len(events) != len(outputs):
            return None
        trace_count += 1
        node = 0
        for event, output in zip(events, outputs):
            existing = edges[node].get(event)
            if existing is not None:
                old_output, target = existing
                if old_output != output:
                    return None
                node = target
            else:
                target = len(edges)
                edges.append({})
                edges[node][event] = (output, target)
                node = target

    partition = _Partition(edges)
    # RPNI-style red/blue learning. Only frontier states are considered for
    # merging into established states; incompatible candidates are promoted.
    red = [0]
    blue = {
        partition.find(target)
        for _, target in partition.edges[0].values()
    }
    while blue:
        candidate = min(blue)
        blue.remove(candidate)
        merged = False
        for established in red:
            trial = partition.clone()
            if trial.merge(established, candidate):
                partition = trial
                merged = True
                break
        if not merged:
            representative = partition.find(candidate)
            if representative not in red:
                red.append(representative)
        red = [partition.find(state) for state in red]
        blue = set()
        for state in red:
            for _, target in partition.edges[partition.find(state)].values():
                target_root = partition.find(target)
                if target_root not in red:
                    blue.add(target_root)

    root_to_state: dict[int, int] = {}
    queue = [partition.find(0)]
    root_to_state[queue[0]] = 0
    result: list[dict[int, tuple[int, int]]] = []
    cursor = 0
    while cursor < len(queue):
        root = queue[cursor]
        row: dict[int, tuple[int, int]] = {}
        for symbol, (output, target_node) in sorted(partition.edges[root].items()):
            target_root = partition.find(target_node)
            if target_root not in root_to_state:
                root_to_state[target_root] = len(queue)
                queue.append(target_root)
            row[symbol] = (output, root_to_state[target_root])
        result.append(row)
        cursor += 1

    return StatefulPrimitive(tuple(result), 0, trace_count)
