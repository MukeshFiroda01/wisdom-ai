"""Regression tests for G5 policy-order randomization and shared setup accounting."""
from research.nra_event.benchmark_active_version_space import run


def test_policy_execution_order_is_randomized_and_fully_counted():
    result = run(
        seed=20261223,
        tasks=4,
        train_examples=1,
        query_pool_size=2,
        heldout_size=2,
        max_depth=2,
        signature_probe_size=1,
        target_depth=1,
    )
    assert result["policy_execution_order_randomized_per_task"] is True
    assert result["policy_execution_counts"] == {
        "active": 4,
        "fixed": 4,
        "behavior_uniform": 4,
        "mdl_behavior": 4,
    }
    assert sum(result["policy_execution_counts"].values()) == 16
    orders = result["policy_execution_orders"]
    assert len(orders) == 4
    assert all(sorted(order) == sorted(result["policy_execution_counts"]) for order in orders)
    assert len({tuple(order) for order in orders}) > 1
    repeat = run(seed=20261223, tasks=4, train_examples=1, query_pool_size=2,
                 heldout_size=2, max_depth=2, signature_probe_size=1, target_depth=1)
    assert repeat["policy_execution_orders"] == orders


def test_shared_setup_cost_is_reported_and_amortized_for_every_policy():
    result = run(
        seed=20261224,
        tasks=3,
        train_examples=1,
        query_pool_size=2,
        heldout_size=2,
        max_depth=2,
        signature_probe_size=1,
        target_depth=1,
    )
    assert result["mean_shared_task_setup_wall_ms"] >= 0
    assert result["mean_shared_task_setup_cpu_ms"] >= 0
    assert "External oracle/network latency" in result["timing_scope"]
    for policy in ("active", "fixed", "behavior_uniform", "mdl_behavior"):
        metrics = result["policies"][policy]
        assert metrics["mean_amortized_wall_ms_including_shared_task_setup"] >= 0
        assert metrics["mean_amortized_cpu_ms_including_shared_task_setup"] >= 0
