from research.nra_event.benchmark_contextual_mean_variance import run


def test_mean_variance_benchmark_reports_both_controls():
    result = run(tasks=2, train_size=100, validation_size=50, seed=9)
    assert [row["family"] for row in result["families"]] == ["true_switch", "variance_only"]
    for row in result["families"]:
        assert row["tasks_evaluated"] + row["tasks_abstained"] == 2
        assert "mean_plus_variance_vs_variance_only" in row
