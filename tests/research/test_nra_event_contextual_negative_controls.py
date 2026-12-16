from research.nra_event.benchmark_contextual_negative_controls import _wilson, run


def test_wilson_interval_contains_observed_rate():
    interval = _wilson(4, 10)
    assert interval is not None
    assert 0.0 <= interval[0] <= 0.4 <= interval[1] <= 1.0


def test_wilson_interval_handles_zero_trials():
    assert _wilson(0, 0) is None


def test_negative_control_benchmark_reports_uncertainty():
    result = run(tasks=1, seed=17)
    assert len(result["controls"]) == 2
    for control in result["controls"]:
        assert control["tasks"] == 1
        assert len(control["false_acceptance_wilson_95"]) == 2
