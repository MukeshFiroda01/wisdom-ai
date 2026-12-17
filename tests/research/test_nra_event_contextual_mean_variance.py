from research.nra_event.benchmark_contextual_mean_variance import run


def test_mean_variance_benchmark_reports_independent_task_counts():
    result = run(tasks=2, train_size=100, validation_size=50, test_size=50, seed=9)
    assert [row["family"] for row in result["families"]] == [
        "true_switch", "variance_only", "gradual_transition"
    ]
    for row in result["families"]:
        assert row["global_model_abstained"] <= 2
        assert row["variance_model_evaluated"] + row["variance_model_abstained"] == 2
        assert row["contextual_model_evaluated"] + row["contextual_mean_model_abstained"] == 2
        assert "bootstrap_95_ci" in row["variance_model_vs_global_validation"]
        assert "contextual_vs_global_clean_test_mae_gain" in row
        assert "contextual_vs_variance_noisy_test_log_score_gain" in row
        assert "contextual_mean_plus_variance_vs_wls_validation" in row
        assert "wls_vs_ols_clean_test_mae_gain" in row
        assert "contextual_vs_wls_clean_test_mae_gain" in row
        assert "contextual_vs_wls_noisy_test_log_score_gain" in row
