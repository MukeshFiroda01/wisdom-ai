"""Tests for the strict-disjoint G6 multi-seed sweep."""
from __future__ import annotations

import pytest

from research.nra_event.benchmark_stateful_disjoint_sweep import run_disjoint_sweep


def test_disjoint_sweep_uses_zero_overlap_and_preserves_seed_level_results():
    result = run_disjoint_sweep(
        tasks=1, seeds=(11, 12), state_sizes=(2,), budgets=(1, 2),
        train_length=3, test_sequences=2,
    )
    assert result["configuration"]["sequence_split_protocol"] == "strict_unique_disjoint"
    assert len(result["runs"]) == 2
    assert all(
        row["configuration"]["sequence_split_protocol"] == "strict_unique_disjoint"
        for row in result["runs"]
    )
    assert all(
        row["maximum_mean_train_test_overlap_per_task"] == 0
        for row in result["aggregate"]
    )
    assert all(row["seed_count"] == 2 for row in result["aggregate"])
    modular_rows = [row for row in result["aggregate"] if row["family"] == "modular"]
    assert modular_rows
    assert all(row["random_mealy_nominal_states"] is None for row in modular_rows)


def test_disjoint_sweep_rejects_capacity_overflow_and_duplicate_seeds():
    with pytest.raises(ValueError, match="strict binary split"):
        run_disjoint_sweep(
            tasks=1, seeds=(1,), state_sizes=(2,), budgets=(4,),
            train_length=2, test_sequences=2,
        )
    with pytest.raises(ValueError, match="unique"):
        run_disjoint_sweep(
            tasks=1, seeds=(1, 1), state_sizes=(2,), budgets=(1,),
            train_length=3, test_sequences=1,
        )
