from research.nra_event.benchmark_contextual_variance_aware_validation import run


def test_variance_aware_validation_reports_all_control_families():
    result = run(tasks=2, train_size=100, validation_size=100, seed=73)
    assert [row["family"] for row in result["families"]] == [
        "true_switch", "variance_only", "gradual_transition"
    ]
    for row in result["families"]:
        assert row["contextual_candidates_proposed"] <= 2
        assert row["validation_tasks_scored"] == len(row["task_log_score_gains"])
        assert row["contextual_validation_wins"] <= row["validation_tasks_scored"]
        if row["validation_tasks_scored"]:
            assert 0.0 <= row["contextual_validation_win_rate"] <= 1.0
