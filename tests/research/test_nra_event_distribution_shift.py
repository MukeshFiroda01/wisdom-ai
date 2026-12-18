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
        "near_collinear_train_then_reversal",
        "target_mechanism_drift",
    ]
    for row in result["results"]:
        assert row["sparse_acceptances"] + row["sparse_abstentions"] == 2
        assert 0.0 <= row["sparse_coverage"] <= 1.0
        assert row["dense_least_squares_test_rmse_mean"] >= 0.0
        assert row["noise_floor_rmse_mean"] >= 0.0
        assert row["wrong_supports_among_acceptances"] >= 0



def test_multiseed_shift_benchmark_aggregates_with_wilson_intervals():
    from research.nra_event.benchmark_sparse_affine_distribution_shift import (
        run_multiseed,
    )

    result = run_multiseed(
        seeds=[11, 12],
        tasks_per_seed=2,
        train_examples=80,
        test_examples=100,
        noise=0.1,
    )
    assert result["seeds"] == [11, 12]
    assert len(result["aggregate_results"]) == 4
    for row in result["aggregate_results"]:
        assert row["tasks"] == 4
        assert row["support_recovery_wilson_95"] is not None
        assert row["wrong_supports_among_acceptances"] >= 0
        assert row["false_discovery_fraction_among_acceptances"] is not None
        assert 0.0 <= row["support_recovery_rate_all_tasks"] <= 1.0


def test_threshold_sensitivity_runs_multiple_predeclared_thresholds():
    from research.nra_event.benchmark_sparse_affine_distribution_shift import (
        run_threshold_sensitivity,
    )

    result = run_threshold_sensitivity(
        seeds=[21],
        thresholds=[0.0, 2.0, 6.0],
        tasks_per_seed=1,
        train_examples=60,
        test_examples=80,
        noise=0.1,
    )
    assert len(result["thresholds"]) == 3
    assert [item["ambiguity_delta_bic"] for item in result["thresholds"]] == [0.0, 2.0, 6.0]
    assert all(len(item["aggregate_results"]) == 4 for item in result["thresholds"])


def test_target_mechanism_drift_is_explicitly_reported():
    result = run(
        tasks=3,
        train_examples=100,
        test_examples=120,
        noise=0.1,
        seed=29,
    )
    drift = next(
        row for row in result["results"]
        if row["condition"] == "target_mechanism_drift"
    )
    assert drift["target_mechanism_changed"] is True
    assert drift["test_target_support"] == [2, 5]
    assert drift["tasks"] == 3
    assert drift["sparse_test_rmse_when_accepted_mean"] is not None
