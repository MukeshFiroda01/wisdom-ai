"""Tests for paired G6 noise robustness protocol."""
from research.nra_event.benchmark_stateful_noise_robustness import (
    _retention,
    run_paired_noise_robustness,
)


def test_paired_noise_protocol_has_disjoint_inputs_and_reports_retention():
    result = run_paired_noise_robustness(
        tasks_per_seed=1, seeds=(11, 12), state_sizes=(2,),
        budgets=(2,), train_length=3, test_sequences=2,
        noise_rates=(0.05,), bootstrap_repetitions=100,
    )
    assert result["configuration"]["sequence_split"].startswith("unique")
    assert result["configuration"]["clean_test_labels"] is True
    assert all(row["train_test_sequence_overlap"] == 0 for row in result["runs"])
    assert len(result["summaries"]) == 1
    summary = result["summaries"][0]
    assert summary["retention_floor"] == 0.80
    assert "cluster_bootstrap_95_percentile_interval" in summary


def test_retention_is_undefined_without_positive_clean_advantage():
    assert _retention([0.0, -0.1], [0.0, 0.1]) is None


def test_noise_protocol_rejects_sequence_space_overflow():
    import pytest
    with pytest.raises(ValueError, match="finite sequence space"):
        run_paired_noise_robustness(
            tasks_per_seed=1, seeds=(1,), state_sizes=(2,),
            budgets=(5,), train_length=3, test_sequences=4,
            bootstrap_repetitions=100,
        )



def test_retention_interval_is_not_reported_as_valid_when_denominator_draws_are_rare():
    import random
    from research.nra_event.benchmark_stateful_noise_robustness import (
        _cluster_bootstrap_retention,
    )

    def row(clean_candidate, clean_comparator):
        return {
            "clean_candidate_exact_rate": clean_candidate,
            "clean_comparator_exact_rate": clean_comparator,
            "stress": {
                "0.05": {
                    "candidate_exact_rate": 0.5,
                    "comparator_exact_rate": 0.0,
                }
            },
        }

    rows_by_seed = {
        1: [row(1.0, 0.0), row(0.0, 2.0)],
        2: [row(1.0, 0.0), row(0.0, 2.0)],
    }
    summary = _cluster_bootstrap_retention(
        rows_by_seed,
        0.05,
        repetitions=2000,
        rng=random.Random(123),
    )

    assert summary["positive_clean_advantage"] is False
    assert summary["valid_bootstrap_fraction"] < 0.95
    assert summary["bootstrap_interval_valid"] is False
    assert summary["cluster_bootstrap_95_percentile_interval"] == [None, None]
    assert summary["conditional_interval_given_positive_clean_advantage"][0] is not None
    assert summary["threshold_pass"] is False
    assert summary["bootstrap_interval_status"] == "undefined_nonpositive_clean_advantage"
