from research.nra_event.benchmark_active_version_space import run


def test_optional_heap_profile_reports_all_query_policies():
    result = run(
        seed=71,
        tasks=2,
        train_examples=2,
        query_pool_size=8,
        heldout_size=5,
        max_depth=2,
        signature_probe_size=3,
        target_depth=1,
        measure_memory=True,
    )
    assert result["memory_profiling_enabled"] is True
    for policy in ("active", "fixed", "behavior_uniform", "mdl_behavior"):
        row = result["policies"][policy]
        assert row["mean_peak_python_heap_bytes_per_task"] > 0
        assert row["max_peak_python_heap_bytes"] >= row["mean_peak_python_heap_bytes_per_task"]


def test_memory_profiling_is_opt_in_and_does_not_change_exact_results():
    kwargs = dict(
        seed=72,
        tasks=3,
        train_examples=2,
        query_pool_size=8,
        heldout_size=5,
        max_depth=2,
        signature_probe_size=3,
        target_depth=1,
    )
    plain = run(**kwargs)
    profiled = run(**kwargs, measure_memory=True)
    for policy in ("active", "fixed", "behavior_uniform", "mdl_behavior"):
        assert plain["policies"][policy]["heldout_exact_tasks"] == profiled["policies"][policy]["heldout_exact_tasks"]
        assert plain["policies"][policy]["mean_oracle_queries"] == profiled["policies"][policy]["mean_oracle_queries"]
