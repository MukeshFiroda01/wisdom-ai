from research.nra_event.benchmark_residual_drift_detection import run


def test_residual_drift_detection_reports_stable_shift_and_drift_conditions():
    result = run(
        seeds=[31, 32],
        tasks_per_seed=2,
        train_examples=100,
        calibration_sizes=[10, 30],
        noise=0.2,
    )
    assert result["calibration_sizes"] == [10, 30]
    assert len(result["results"]) == 28
    assert result["empirical_reference_blocks"] == 200
    for row in result["results"]:
        assert row["tasks"] == 4
        assert 0.0 <= row["alarm_rate"] <= 1.0
        assert row["wilson_95"] is not None
        assert row["alarms"] <= row["tasks"]
        assert row["detector"] in {"gaussian_variance_approximation", "independent_empirical_95th_percentile"}
        assert "mechanism_drift_strength" in row
        assert "outcome_noise_scale" in row
        if row["mechanism_drift_strength"] == 0.0:
            assert row["false_alarms"] == row["alarms"]
            assert row["false_alarm_rate"] == row["alarm_rate"]
            assert row["detection_rate"] is None
        else:
            assert row["condition"].startswith("mechanism_drift_")
            assert 0.0 < row["mechanism_drift_strength"] <= 1.0
            assert row["misses"] == row["tasks"] - row["alarms"]
            assert row["detection_rate"] == row["alarm_rate"]
            assert row["false_alarm_rate"] is None


def test_drift_monitor_does_not_claim_adaptation():
    result = run(
        seeds=[41],
        tasks_per_seed=1,
        train_examples=80,
        calibration_sizes=[10],
        noise=0.2,
        empirical_blocks=20,
    )
    assert any("does not adapt" in item.lower() for item in result["limitations"])
