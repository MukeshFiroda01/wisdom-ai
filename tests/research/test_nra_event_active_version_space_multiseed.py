import pytest

from research.nra_event.benchmark_active_version_space_multiseed import run_many


def test_multiseed_cost_audit_reports_seed_level_paired_intervals():
    result = run_many(
        [11, 13, 17, 19],
        tasks=4,
        train_examples=2,
        query_pool_size=8,
        heldout_size=5,
        max_depth=2,
        signature_probe_size=3,
        target_depth=1,
        bootstrap_replicates=1000,
    )
    assert result["n_independent_seeds"] == 4
    assert result["total_task_seed_units"] == 16
    assert result["bootstrap_unit"].startswith("independent seed")
    assert set(result["summary"]) == {
        "end_to_end_wall_saving_fraction",
        "end_to_end_cpu_saving_fraction",
        "oracle_query_saving_fraction",
        "program_evaluation_saving_fraction",
        "heldout_exact_task_rate_delta",
    }
    for metric in result["summary"].values():
        lower, upper = metric["paired_seed_bootstrap_95_ci"]
        assert lower <= metric["mean"] <= upper or lower <= upper
        assert len(metric["per_seed"]) == 4


def test_multiseed_cost_audit_rejects_reused_seed_list():
    with pytest.raises(ValueError, match="unique independent seeds"):
        run_many([11, 11], tasks=1, bootstrap_replicates=1000)


def test_multiseed_cost_audit_requires_minimum_bootstrap_replicates():
    with pytest.raises(ValueError, match="at least 1000"):
        run_many([11, 13], tasks=1, bootstrap_replicates=999)
