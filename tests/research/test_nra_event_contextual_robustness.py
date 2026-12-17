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
        assert sum(row["selected_context_feature_counts"].values()) == row["tasks_accepted"]
        assert 0.0 <= row["contextual_acceptance_rate"] <= 1.0
        if row["family"] == "true_switch":
            assert row["negative_control_false_context_acceptances"] is None
        else:
            assert row["negative_control_false_context_acceptances"] == row["tasks_accepted"]
            assert row["negative_control_false_context_acceptance_rate"] == (
                row["tasks_accepted"] / 2
            )
