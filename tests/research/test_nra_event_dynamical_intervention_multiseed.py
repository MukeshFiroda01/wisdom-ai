"""Multi-seed dynamical intervention benchmark tests."""
import pytest

from research.nra_event.benchmark_dynamical_intervention_multiseed import run_multiseed


def test_multiseed_benchmark_reports_seed_cluster_uncertainty():
    result = run_multiseed(
        [11, 12, 13, 14, 15],
        observational_samples=300,
        intervention_sizes=[100, 250],
        test_samples=400,
        bootstrap_replicates=1000,
    )
    assert result["design"]["bootstrap_unit"] == "independent seed"
    assert len(result["summaries"]) == 2
    for summary in result["summaries"]:
        assert summary["seed_count"] == 5
        assert len(summary["matched_relative_rmse_reduction_seed_bootstrap_95_ci"]) == 2
        assert len(summary["per_seed_relative_rmse_reductions"]) == 5


def test_multiseed_benchmark_rejects_duplicate_seeds():
    with pytest.raises(ValueError, match="distinct seeds"):
        run_multiseed([1, 1, 2, 3, 4], bootstrap_replicates=1000)
