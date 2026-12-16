"""Tests for validation-sample-size stress experiments."""
from __future__ import annotations

from research.nra_event.benchmark_contextual_validation_scaling import (
    _wilson,
    run,
)


def test_wilson_interval_contains_observed_rate() -> None:
    interval = _wilson(4, 10)
    assert interval is not None
    assert interval[0] <= 0.4 <= interval[1]


def test_scaling_benchmark_reports_both_families_and_sizes() -> None:
    result = run(tasks=2, validation_sizes=(40, 80), seed=17)
    assert result["validation_sizes"] == [40, 80]
    assert result["validation_samples_are_fresh_per_size"] is True
    assert [row["family"] for row in result["results"]] == [
        "true_switch",
        "variance_only",
    ]
    for family in result["results"]:
        assert len(family["validation_size_results"]) == 2
        for row in family["validation_size_results"]:
            assert row["candidate_proposed"] <= 2
            assert row["validation_accepted"] <= row["candidate_proposed"]
            assert row["acceptance_rate_wilson_95"] is not None or row["candidate_proposed"] == 0
