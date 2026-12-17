from research.nra_event.benchmark_affine_discovery import run_benchmark


def test_affine_benchmark_separates_positive_and_negative_controls():
    result = run_benchmark([11, 12, 13], tasks_per_condition=5)

    assert result["positive"]["tasks"] == 15
    assert result["positive"]["exact_holdout_successes"] == 15
    assert result["negative_controls"]["tasks"] == 30
    assert result["negative_controls"]["rejected"] == 30
    assert result["negative_controls"]["false_acceptances"] == 0


def test_affine_benchmark_is_deterministic_except_for_timing():
    first = run_benchmark([101], tasks_per_condition=3)
    second = run_benchmark([101], tasks_per_condition=3)

    assert first["positive"] == second["positive"]
    assert first["negative_controls"] == second["negative_controls"]
    assert first["per_seed"] == second["per_seed"]
