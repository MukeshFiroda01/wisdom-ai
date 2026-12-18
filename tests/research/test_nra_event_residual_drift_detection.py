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
    assert len(result["results"]) == 6
    for row in result["results"]:
        assert row["tasks"] == 4
        assert 0.0 <= row["alarm_rate"] <= 1.0
        assert row["wilson_95"] is not None
        assert row["alarms"] <= row["tasks"]


def test_drift_monitor_does_not_claim_adaptation():
    result = run(
        seeds=[41],
        tasks_per_seed=1,
        train_examples=80,
        calibration_sizes=[10],
        noise=0.2,
    )
    assert any("does not adapt" in item.lower() for item in result["limitations"])
