import pytest

from research.nra_event.benchmark_g5_oracle_cost_sensitivity import summarize


def _row(seed, active_q, fixed_q, active_local, fixed_local):
    return {
        "seed": seed,
        "tasks": 100,
        "policies": {
            "active": {"heldout_exact_tasks": 100, "mean_oracle_queries": active_q,
                       "mean_local_wall_ms": active_local},
            "fixed": {"heldout_exact_tasks": 100, "mean_oracle_queries": fixed_q,
                      "mean_local_wall_ms": fixed_local},
            "behavior_uniform": {"heldout_exact_tasks": 100},
            "mdl_behavior": {"heldout_exact_tasks": 100},
        },
    }


def test_cost_sensitivity_separates_measured_local_cost_from_oracle_cost():
    result = summarize([
        _row(1, 0.2, 0.3, 0.4, 0.38),
        _row(2, 0.2, 0.3, 0.4, 0.38),
    ], bootstrap_replicates=1000)
    assert result["active_vs_fixed"]["mean_query_reduction_fraction"] == pytest.approx(1 / 3)
    zero_latency = result["oracle_latency_cost_sensitivity"][0]
    assert zero_latency["mean_cost_saving_fraction"] < 0
    high_latency = result["oracle_latency_cost_sensitivity"][-1]
    assert high_latency["mean_cost_saving_fraction"] > 0.3
    assert "modeled scenarios" in result["g5_gate_note"]
