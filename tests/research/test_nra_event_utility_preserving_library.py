from research.nra_event.benchmark_utility_preserving_library import run


def test_utility_preserving_library_benchmark_reports_heldout_metrics() -> None:
    report = run(seeds=(20261217,))

    assert report["benchmark"] == "utility_preserving_shared_program_library"
    assert report["training_examples_per_discovery_task"] == 6
    assert report["discovery_examples_per_task"] == 4
    assert report["validation_examples_per_task"] == 2
    assert report["training_tasks_per_seed"] == 12
    assert report["heldout_compositions_per_seed"] == 6

    seed = report["per_seed"][0]
    assert 0.0 <= seed["utility_validation_task_accuracy"] <= 1.0
    assert seed["utility_validation_examples_total"] == 24
    assert seed["utility_selection_candidates_examined"] > 0

    for method in ("direct_depth3", "phrase_library", "utility_library"):
        summary = report["summary"][method]
        assert summary["heldout_total"] == 6
        assert 0 <= summary["heldout_exact"] <= 6
        assert 0.0 <= summary["heldout_exact_rate"] <= 1.0
