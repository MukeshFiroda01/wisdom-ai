from research.nra_event.benchmark_stateful_corruption import run


def test_corruption_audit_reports_abstention_and_wrong_acceptance_separately():
    result = run(
        seeds=(11, 12, 13),
        tasks_per_seed=3,
        train_episodes=8,
        train_length=5,
        test_sequences=10,
        noise_rates=(0.0, 0.10),
        bootstrap_replicates=1000,
    )
    assert len(result["summary"]) == 6
    for row in result["summary"]:
        assert row["task_count"] == 9
        if row["learner"] != "prefix_tree":
            retention = row["advantage_retention"]
            assert retention["comparison_baseline"] == "prefix_tree"
            assert retention["gate_floor"] == 0.80
            assert retention["positive_clean_advantage_seeds"] <= 3
        for metric in (
            "exact_rate_all_tasks",
            "proposal_rate",
            "wrong_accepted_rate",
            "exact_rate_among_proposals",
        ):
            assert 0.0 <= row[metric]["mean"] <= 1.0
            low, high = row[metric]["seed_bootstrap_95_ci"]
            assert 0.0 <= low <= high <= 1.0


def test_corruption_audit_is_deterministic():
    kwargs = dict(
        seeds=(21, 22),
        tasks_per_seed=2,
        train_episodes=6,
        train_length=4,
        test_sequences=8,
        noise_rates=(0.0, 0.05),
        bootstrap_replicates=1000,
    )
    first = run(**kwargs)
    second = run(**kwargs)
    assert first["summary"] == second["summary"]
    assert first["per_task"] == second["per_task"]
