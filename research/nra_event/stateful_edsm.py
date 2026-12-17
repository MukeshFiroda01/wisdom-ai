"""Evidence-driven state merging for deterministic Mealy transducers.

This is an independently implemented Blue-Fringe-style baseline. It adapts
evidence-driven state merging to Mealy machines: a candidate red/blue merge is
compatible only when overlapping transitions emit the same output, and its
score is the number of distinct successor-state merges that compatibility
forces. The highest-scoring compatible candidate is merged first.

This is an EDSM-inspired Mealy adaptation, not a claim of bit-for-bit
equivalence to a particular published DFA-EDSM implementation.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

Trace = tuple[Sequence[int], Sequence[int]]
Edge = tuple[int, int]


@dataclass(frozen=True)
class EDSMMealy:
    transitions: tuple[dict[int, Edge], ...]
    initial_state: int = 0
    training_traces: int = 0

    @property
    def state_count(self) -> int:
        return len(self.transitions)

    def apply(self, events: Sequence[int]) -> tuple[int, ...] | None:
        state = self.initial_state
        outputs = []
        for event in events:
            edge = self.transitions[state].get(event)
            if edge is None:
                return None
            output, state = edge
            outputs.append(output)
        return tuple(outputs)


class _MergeState:
    def __init__(self, rows: list[dict[int, Edge]]) -> None:
        self.parent = list(range(len(rows)))
        self.rows = [dict(row) for row in rows]

    def find(self, state: int) -> int:
        while self.parent[state] != state:
            self.parent[state] = self.parent[self.parent[state]]
            state = self.parent[state]
        return state

    @staticmethod
    def _close(
        first: int,
        second: int,
        parent: list[int],
        rows: list[dict[int, Edge]],
        *,
        commit: bool,
    ) -> tuple[int, set[tuple[int, int]]] | None:
        """Compute recursive compatibility closure, optionally committing it."""
        def find(state: int) -> int:
            while parent[state] != state:
                parent[state] = parent[parent[state]]
                state = parent[state]
            return state

        pending = [(first, second)]
        required: set[tuple[int, int]] = set()
        while pending:
            left, right = find(pending.pop()[0]), find(pending[-1][1]) if False else -1
            # Pop explicitly so both endpoints are normalized against the
            # evolving local partition.
            # (The expression above is intentionally avoided below.)
            raise AssertionError("unreachable")
        return len(required), required

    def evidence(self, first: int, second: int) -> tuple[int, set[tuple[int, int]]] | None:
        """Return forced merge count/pairs, or None if output conflicts arise."""
        parent = self.parent.copy()
        rows = [dict(row) for row in self.rows]
        pending = [(self.find(first), self.find(second))]
        required: set[tuple[int, int]] = set()

        def find(state: int) -> int:
            while parent[state] != state:
                parent[state] = parent[parent[state]]
                state = parent[state]
            return state

        while pending:
            left, right = pending.pop()
            left, right = find(left), find(right)
            if left == right:
                continue
            pair = (min(left, right), max(left, right))
            if pair in required:
                continue
            required.add(pair)
            merged = dict(rows[left])
            for symbol, (out_b, target_b) in rows[right].items():
                previous = merged.get(symbol)
                if previous is not None:
                    out_a, target_a = previous
                    if out_a != out_b:
                        return None
                    pending.append((target_a, target_b))
                else:
                    merged[symbol] = (out_b, target_b)
            parent[right] = left
            rows[left] = merged
            rows[right] = {}

        return len(required), required

    def merge(self, pairs: set[tuple[int, int]]) -> bool:
        """Commit a previously scored closure, re-closing under new unions."""
        pending = list(sorted(pairs, reverse=True))
        while pending:
            left, right = pending.pop()
            left, right = self.find(left), self.find(right)
            if left == right:
                continue
            if right < left:
                left, right = right, left

            merged = dict(self.rows[left])
            forced = []
            for symbol, (out_b, target_b) in self.rows[right].items():
                previous = merged.get(symbol)
                if previous is None:
                    merged[symbol] = (out_b, target_b)
                    continue
                out_a, target_a = previous
                if out_a != out_b:
                    return False
                forced.append((target_a, target_b))

            self.parent[right] = left
            self.rows[left] = merged
            self.rows[right] = {}
            pending.extend(forced)
        return True


def discover_edsm_mealy(examples: Sequence[Trace]) -> EDSMMealy | None:
    """Learn a partial deterministic Mealy machine using evidence-ranked merges."""
    if not examples:
        return None

    rows: list[dict[int, Edge]] = [{}]
    for raw_events, raw_outputs in examples:
        events, outputs = tuple(raw_events), tuple(raw_outputs)
        if len(events) != len(outputs):
            return None
        state = 0
        for event, output in zip(events, outputs):
            edge = rows[state].get(event)
            if edge is None:
                target = len(rows)
                rows.append({})
                rows[state][event] = (output, target)
                state = target
            else:
                old_output, target = edge
                if old_output != output:
                    return None
                state = target

    partition = _MergeState(rows)
    red = {0}
    blue = {partition.find(target) for _, target in partition.rows[0].values()}

    while blue:
        candidates = []
        for blue_state in sorted(blue):
            for red_state in sorted(red):
                evidence = partition.evidence(red_state, blue_state)
                if evidence is not None:
                    score, pairs = evidence
                    # Deterministic tie-breaking: evidence, then red/blue ids.
                    candidates.append((score, -red_state, -blue_state, pairs))
        if candidates:
            _, _, _, chosen_pairs = max(candidates, key=lambda item: item[:3])
            if not partition.merge(chosen_pairs):
                return None
        else:
            promoted = min(blue)
            red.add(partition.find(promoted))

        red = {partition.find(state) for state in red}
        blue = set()
        for state in red:
            for _, target in partition.rows[partition.find(state)].values():
                root = partition.find(target)
                if root not in red:
                    blue.add(root)

    root = partition.find(0)
    mapping = {root: 0}
    queue = [root]
    result: list[dict[int, Edge]] = []
    cursor = 0
    while cursor < len(queue):
        current = queue[cursor]
        row: dict[int, Edge] = {}
        for symbol, (output, target) in sorted(partition.rows[current].items()):
            target_root = partition.find(target)
            if target_root not in mapping:
                mapping[target_root] = len(queue)
                queue.append(target_root)
            row[symbol] = (output, mapping[target_root])
        result.append(row)
        cursor += 1

    return EDSMMealy(tuple(result), 0, len(examples))
