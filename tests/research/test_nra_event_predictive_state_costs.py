from research.nra_event.benchmark_predictive_state_costs import run


def test_isolated_predictive_state_cost_benchmark_smoke():
    result = run(seeds=2, dimensions=3, train_steps=40, test_steps=12, repeats=3)
    assert result["seeds"] == 2
    assert set(result["methods"]) == {"replay", "incremental", "memoized"}
    assert result["methods"]["replay"]["rmse"][0] < 1e-10
    assert result["methods"]["incremental"]["rmse"][0] < 1e-10
    assert result["methods"]["memoized"]["rmse"][0] < 1e-10
    assert result["methods"]["incremental"]["transition_evaluations"][0] == 12
    assert result["methods"]["memoized"]["retained_state_bytes_float64"][0] > 0
    assert set(result["reuse_break_even_estimates"]) == {1, 10, 100, 1000}
