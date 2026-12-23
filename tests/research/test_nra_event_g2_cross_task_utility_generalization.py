import pytest

from research.nra_event.benchmark_g2_cross_task_utility_generalization import summarize


def _row(seed, base, library, saving):
    return {
        "seed": seed,
        "heldout_unique_programs": 204,
        "total_setup_wall_ms": 10.0,
        "baseline": {"exact_rate": base},
        "cross_task_utility": {
            "exact_rate": library,
            "end_to_end_wall_saving_fraction": saving,
            "break_even_reuses": 20,
        },
    }


def test_summary_uses_seed_level_bootstrap_and_separates_accuracy_from_cost():
    result = summarize([
        _row(1, 0.98, 0.96, -0.1),
        _row(2, 0.97, 0.95, -0.2),
    ], bootstrap_replicates=1000)
    assert result["seed_count"] == 2
    assert result["heldout_unique_programs"] == 204
    assert result["cross_task_utility_mean_exact_rate"] == 0.955
    assert result["paired_exact_delta_mean"] == pytest.approx(-0.02)
    assert result["mean_end_to_end_cost_saving_fraction"] == pytest.approx(-0.15)
    assert result["seeds_at_or_above_95_percent"] == 2
