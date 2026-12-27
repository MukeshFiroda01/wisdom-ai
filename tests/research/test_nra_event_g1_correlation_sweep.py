import numpy as np
import pytest

from research.nra_event.benchmark_contextual_alternative_nulls import _sample
from research.nra_event.benchmark_g1_correlation_sweep import run, _ratio_ci


def test_sample_correlation_parameter_is_respected_at_endpoints():
    x, _ = _sample(
        np.random.default_rng(44), "high_dimensional_selection", 2000, 0.04,
        correlation_x0_x5=1.0, correlation_x1_x6=0.0,
    )
    assert np.array_equal(x[:, 0], x[:, 5])
    assert abs(float(np.corrcoef(x[:, 1], x[:, 6])[0, 1])) < 0.06


def test_sample_correlation_parameter_is_respected_interior():
    x, _ = _sample(
        np.random.default_rng(45), "high_dimensional_selection", 50000, 0.04,
        correlation_x0_x5=0.5, correlation_x1_x6=0.8,
    )
    assert float(np.corrcoef(x[:, 0], x[:, 5])[0, 1]) == pytest.approx(0.5, abs=0.015)
    assert float(np.corrcoef(x[:, 1], x[:, 6])[0, 1]) == pytest.approx(0.8, abs=0.015)


def test_sample_rejects_invalid_correlation():
    with pytest.raises(ValueError, match=r"\[0, 1\]"):
        _sample(np.random.default_rng(1), "high_dimensional_selection", 100, 0.04, correlation_x0_x5=1.01)


def test_seed_cluster_ratio_handles_zero_verifier_denominator():
    result = _ratio_ci([0, 0, 0], [0, 0, 0], 123, replicates=1000)
    assert result["estimate"] is None
    assert result["seed_cluster_95_ci"] is None


def test_correlation_sweep_small_run_is_paired_and_reports_all_metrics():
    result = run(
        seeds=(11, 12), correlations=(0.0, 1.0),
        families=("high_dimensional_selection",), tasks_per_family=2,
        train_size=100, validation_size=100,
    )
    assert result["protocol"]["total_requested_tasks"] == 8
    assert result["protocol"]["paired_design"].startswith("same seed/family/task RNG")
    assert [row["predictor_correlation_rho"] for row in result["results"]] == [0.0, 1.0]
    assert all(row["tasks_requested"] == 4 for row in result["results"])
    assert all(row["false_accept_rate_among_all_null_tasks"]["estimate"] is not None for row in result["results"])
