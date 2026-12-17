from research.nra_event.benchmark_sparse_affine_distribution_shift import run


def test_distribution_shift_benchmark_reports_all_conditions_and_coverage():
    result = run(
        tasks=2,
        train_examples=80,
        test_examples=100,
        noise=0.1,
        seed=17,
    )
    assert [row["condition"] for row in result["results"]] == [
        "no_shift",
        "moderate_shift",
        "correlation_reversal",
    ]
    for row in result["results"]:
        assert row["sparse_acceptances"] + row["sparse_abstentions"] == 2
        assert 0.0 <= row["sparse_coverage"] <= 1.0
        assert row["dense_least_squares_test_rmse_mean"] >= 0.0
        assert row["noise_floor_rmse_mean"] >= 0.0
