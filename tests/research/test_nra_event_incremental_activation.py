"""Correctness tests for incremental activation-state updates."""
from __future__ import annotations

import random

import pytest

from research.nra_event.incremental_activation import IncrementalActivation


def test_incremental_updates_match_full_recomputation() -> None:
    edges = [
        (0, 3, 0.15), (0, 4, 0.10), (1, 3, 0.10),
        (2, 4, 0.25), (3, 5, 0.30), (4, 5, 0.20),
    ]
    state = IncrementalActivation(6, edges, threshold=0.2, initially_active=[0])
    rng = random.Random(19)
    for _ in range(100):
        changes = [(rng.randrange(6), bool(rng.randrange(2))) for _ in range(3)]
        incremental = state.update(changes)
        assert incremental == state.full_recompute()


def test_noop_and_repeated_activation_do_not_double_count() -> None:
    state = IncrementalActivation(3, [(0, 2, 0.5)])
    assert state.update([(0, True)]) == [False, False, True]
    assert state.update([(0, True)]) == [False, False, True]
    assert state.update([(0, False)]) == [False, False, False]


def test_disabling_source_removes_its_contribution_only() -> None:
    state = IncrementalActivation(
        4, [(0, 3, 0.2), (1, 3, 0.3)], initially_active=[0, 1]
    )
    assert state.outputs()[3] is True
    assert state.update([(0, False)])[3] is True
    assert state.update([(1, False)])[3] is False


def test_invalid_nodes_and_non_boolean_states_are_rejected() -> None:
    with pytest.raises(IndexError):
        IncrementalActivation(2, [(0, 2, 1.0)])
    state = IncrementalActivation(2, [])
    with pytest.raises(TypeError):
        state.update([(0, 1)])  # type: ignore[list-item]
    with pytest.raises(IndexError):
        state.update([(2, True)])


def test_duplicate_changes_are_applied_in_order() -> None:
    state = IncrementalActivation(2, [(0, 1, 0.4)])
    assert state.update([(0, True), (0, False), (0, True)])[1] is True
    assert state.active_sources == (0,)


def test_output_deltas_match_full_outputs_and_only_report_transitions() -> None:
    state = IncrementalActivation(
        5,
        [(0, 2, 0.2), (1, 2, 0.2), (3, 4, 0.4)],
        threshold=0.3,
    )
    assert state.update_deltas([(0, True)]) == {}
    assert state.outputs() == state.full_recompute()
    assert state.update_deltas([(1, True)]) == {2: True}
    assert state.outputs() == state.full_recompute()
    assert state.update_deltas([(0, False)]) == {2: False}
    assert state.outputs() == state.full_recompute()
    assert state.update_deltas([(1, False)]) == {}
    assert state.outputs() == state.full_recompute()


def test_output_deltas_handle_multiple_changes_to_same_target_atomically() -> None:
    state = IncrementalActivation(
        4,
        [(0, 3, 0.2), (1, 3, 0.2), (2, 3, 0.2)],
        threshold=0.3,
    )
    # The target crosses the threshold during the batch; final delta is one transition.
    assert state.update_deltas([(0, True), (1, True)]) == {3: True}
    assert state.outputs() == state.full_recompute()
    # Removing both sources in one batch returns only the final state transition.
    assert state.update_deltas([(0, False), (1, False)]) == {3: False}
    assert state.outputs() == state.full_recompute()


def test_full_output_update_keeps_delta_cache_synchronized() -> None:
    state = IncrementalActivation(3, [(0, 2, 0.5)])
    assert state.update([(0, True)]) == state.full_recompute()
    assert state.update_deltas([(0, False)]) == {2: False}
    assert state.outputs() == state.full_recompute()
