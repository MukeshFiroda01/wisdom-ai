import pytest

from research.nra_event.benchmark_g4_matched_budget_fsm_domain import summarize


def _row(seed, value, task_value):
    base = {
        "mean_exact_sequence_rate": value,
        "exact_composed_task_rate": task_value,
        "setup_wall_ms": 10.0,
    }
    return {
        "seed": seed,
        "configuration": {
            "training_episodes_total_both_routes": 512,
            "training_event_symbols_total_both_routes": 4096,
            "heldout_sequences_total": 1600,
        },
        "compositional_reuse": dict(base),
        "direct_rpni": dict(base),
        "direct_edsm": dict(base),
    }


def test_summary_keeps_seed_level_intervals_and_equal_budget():
    result = summarize([
        _row(1, 0.9, 0.5),
        _row(2, 1.0, 1.0),
    ], bootstrap_replicates=1000)
    assert result["seed_count"] == 2
    assert result["training_episodes_per_seed_per_route"] == 512
    assert result["training_event_symbols_per_seed_per_route"] == 4096
    assert result["methods"]["compositional_reuse"]["mean_exact_sequence_rate"] == pytest.approx(0.95)
