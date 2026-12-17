from research.nra_event.benchmark_contextual_robustness import run


def test_robustness_benchmark_reports_correlated_negative_controls():
    result = run(tasks=2, train_size=100, test_size=100, seed=31)
    assert result["correlated_context_features"] == [0, 5]
    assert result["correlation"] == 0.85
    assert [row["family"] for row in result["results"]] == [
        "true_switch", "variance_only", "variance_distinct_correlated"
    ]
    for row in result["results"]:
        assert row["tasks_accepted"] + row["tasks_abstained"] == 2
        assert len(row["selected_context_features"]) == row["tasks_accepted"]
