from research.nra_event.benchmark_cross_task_utility_library import (
    _select_by_cross_task_utility,
    run,
)


def test_cross_task_selector_only_keeps_utility_improving_macros():
    # The shared reverse/add_one motif should enable depth-two synthesis
    # across tasks that otherwise need three base operators.
    tasks = [
        [([1, 2, 3], [-4, -3, -2]), ([4, 5, 6], [-7, -6, -5])],
        [([2, 3, 4], [-5, -4, -3]), ([5, 6, 7], [-8, -7, -6])],
        [([3, 4, 5], [-6, -5, -4]), ([6, 7, 8], [-9, -8, -7])],
    ]
    result = _select_by_cross_task_utility(
        tasks, max_depth=3, min_task_support=2, max_primitives=4
    )
    assert result["final_training_utility"]["solved"] >= result["baseline_training_utility"]["solved"]
    assert len(result["selected_phrases"]) <= 4
    assert all(len(phrase) == 2 for phrase in result["selected_phrases"])


def test_cross_task_utility_benchmark_reports_heldout_results():
    report = run(seeds=(20261247,))
    assert report["benchmark"] == "cross_task_utility_program_library"
    assert report["training_tasks_per_seed"] == 12
    assert report["timing_repetitions"] == 7
    assert "median of repeated" in report["timing_method"]
    assert report["heldout_compositions_per_seed"] == 6
    assert report["summary"]["direct_depth3"]["heldout_total"] == 6
    assert report["summary"]["cross_task_utility"]["heldout_total"] == 6
    assert 0 <= report["summary"]["cross_task_utility"]["heldout_exact_rate"] <= 1
    assert report["mean_training_depth2_solved_after"] >= report["mean_training_depth2_solved_before"]
