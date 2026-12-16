"""Composition of deterministic stateful transducers.

The first transducer's output symbols become the second transducer's inputs.
Composition is exact on defined transitions; it never fills unknown edges.
"""
from __future__ import annotations

from dataclasses import dataclass

from research.nra_event.stateful_primitives import StatefulPrimitive


@dataclass(frozen=True)
class ComposedStatefulPrimitive:
    transitions: tuple[dict[int, tuple[int, int]], ...]
    initial_state: int = 0

    @property
    def state_count(self) -> int:
        return len(self.transitions)

    def apply(self, events: tuple[int, ...] | list[int]) -> tuple[int, ...] | None:
        state = self.initial_state
        outputs = []
        for event in events:
            transition = self.transitions[state].get(event)
            if transition is None:
                return None
            output, state = transition
            outputs.append(output)
        return tuple(outputs)


def compose_stateful_primitives(
    first: StatefulPrimitive,
    second: StatefulPrimitive,
) -> ComposedStatefulPrimitive:
    """Compose A→B using reachable product states (A_state, B_state).

    A transition emits an intermediate symbol; that symbol is consumed by B.
    The composed transition is undefined if either component lacks the
    required transition. Only reachable product states are materialized.
    """
    start = (first.initial_state, second.initial_state)
    state_ids = {start: 0}
    queue = [start]
    rows: list[dict[int, tuple[int, int]]] = []
    cursor = 0

    while cursor < len(queue):
        first_state, second_state = queue[cursor]
        row: dict[int, tuple[int, int]] = {}
        first_edges = first.transitions[first_state]
        second_edges = second.transitions[second_state]

        for event, (intermediate, first_target) in sorted(first_edges.items()):
            second_edge = second_edges.get(intermediate)
            if second_edge is None:
                continue
            final_output, second_target = second_edge
            target_pair = (first_target, second_target)
            if target_pair not in state_ids:
                state_ids[target_pair] = len(queue)
                queue.append(target_pair)
            row[event] = (final_output, state_ids[target_pair])

        rows.append(row)
        cursor += 1

    return ComposedStatefulPrimitive(tuple(rows))
