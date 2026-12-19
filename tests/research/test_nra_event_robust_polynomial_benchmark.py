from research.nra_event.benchmark_robust_polynomial_discovery import run_robust_benchmark


def test_robust_benchmark_reports_recovery_and_scaling_accounting():
    result = run_robust_benchmark(
        [12, 13], trials_per_seed=3, observation_counts=(5, 7),
        degree=2, outlier_count=1,
    )
    assert [row["observations"] for row in result["results"]] == [5, 7]
    for row in result["results"]:
        assert row["trials"] == 6
        assert (
            row["correct_recoveries"] + row["abstentions"] + row["wrong_acceptances"]
            == row["trials"]
        )
        assert row["candidate_subsets_per_trial"] > 0
        assert row["median_seconds"] >= 0
        assert row["p95_seconds"] >= 0
