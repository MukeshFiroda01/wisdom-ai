"""Incremental activation-state updates for sparse weighted graphs.

This is an isolated research primitive, not a production WISDOM component.
It caches accumulated target scores and applies only the edge contributions
of sources whose activation state changes.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable


class IncrementalActivation:
    def __init__(
        self,
        node_count: int,
        edges: Iterable[tuple[int, int, float]],
        threshold: float = 0.2,
        initially_active: Iterable[int] = (),
    ) -> None:
        if node_count <= 0:
            raise ValueError("node_count must be positive")
        self.node_count = node_count
        self.threshold = float(threshold)
        self.rows: dict[int, list[tuple[int, float]]] = defaultdict(list)
        for source, target, weight in edges:
            self._validate_node(source)
            self._validate_node(target)
            self.rows[source].append((target, float(weight)))

        self.active = [False] * node_count
        self.scores = [0.0] * node_count
        self._outputs = [False] * node_count
        for source in initially_active:
            self._validate_node(source)
            if not self.active[source]:
                self._apply_source(source, 1.0)
                self.active[source] = True

    def _validate_node(self, node: int) -> None:
        if not isinstance(node, int) or isinstance(node, bool):
            raise TypeError("node IDs must be integers")
        if node < 0 or node >= self.node_count:
            raise IndexError(f"node ID out of range: {node}")

    def _apply_source(self, source: int, sign: float) -> None:
        for target, weight in self.rows.get(source, ()):
            self.scores[target] += sign * weight

    def update(self, changes: Iterable[tuple[int, bool]]) -> list[bool]:
        """Apply (source, active) changes and return current threshold outputs."""
        for source, new_state in changes:
            self._validate_node(source)
            if not isinstance(new_state, bool):
                raise TypeError("activation states must be bool")
            old_state = self.active[source]
            if old_state == new_state:
                continue
            self._apply_source(source, 1.0 if new_state else -1.0)
            self.active[source] = new_state
        return self.outputs()

    def outputs(self) -> list[bool]:
        return self._outputs.copy()

    def update_deltas(self, changes: Iterable[tuple[int, bool]]) -> dict[int, bool]:
        """Apply source changes and return only targets whose boolean output changed."""
        touched: set[int] = set()
        for source, new_state in changes:
            self._validate_node(source)
            if not isinstance(new_state, bool):
                raise TypeError("activation states must be bool")
            old_state = self.active[source]
            if old_state == new_state:
                continue
            for target, _weight in self.rows.get(source, ()):
                touched.add(target)
            self._apply_source(source, 1.0 if new_state else -1.0)
            self.active[source] = new_state

        deltas: dict[int, bool] = {}
        for target in touched:
            new_output = self.scores[target] >= self.threshold
            if new_output != self._outputs[target]:
                self._outputs[target] = new_output
                deltas[target] = new_output
        return deltas

    def full_recompute(self) -> list[bool]:
        """Reference implementation used only for correctness comparisons."""
        scores = [0.0] * self.node_count
        for source, is_active in enumerate(self.active):
            if is_active:
                for target, weight in self.rows.get(source, ()):
                    scores[target] += weight
        return [score >= self.threshold for score in scores]

    @property
    def active_sources(self) -> tuple[int, ...]:
        return tuple(i for i, state in enumerate(self.active) if state)
