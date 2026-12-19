from research.nra_event.benchmark_sampled_polynomial_discovery import run_comparison


def test_paired_benchmark_accounts_for_all_trials():
    result = run_comparison(
        [31, 32], trials_per_seed=2, observation_counts=(5, 7),
        degree=2, outlier_count=1, candidate_budget=8,
    )
    assert len(result["results"]) == 2
    for row in result["results"]:
        assert row["trials"] == 4
        for method in ("exhaustive", "sampled"):
            measured = row[method]
            assert (
                measured["correct_recoveries"]
                + measured["abstentions"]
                + measured["wrong_acceptances"]
                == row["trials"]
            )
            assert measured["median_seconds"] >= 0
            assert measured["p95_seconds"] >= 0
