from research.nra_event.benchmark_g2_task_coverage_selector import (
    _select_by_task_coverage,
    run,
)
from research.nra_event.benchmark_g2_unseen_compositions import (
    TRAIN_PROGRAMS,
    _examples,
)


def _training_examples(seed=17):
    return [
        _examples(program, seed * 1009 + index, 6, 8)[0]
        for index, program in enumerate(TRAIN_PROGRAMS)
    ]


def test_task_coverage_selector_is_deterministic_and_training_only():
    examples = _training_examples()
    first = _select_by_task_coverage(
        examples, max_depth=3, min_task_support=3, max_primitives=8
    )
    second = _select_by_task_coverage(
        examples, max_depth=3, min_task_support=3, max_primitives=8
    )
    assert first["selected_phrases"] == second["selected_phrases"]
    assert first["training_task_coverage"] == second["training_task_coverage"]
    assert len(first["selected_phrases"]) <= 8
    assert set(first["selected_phrases"]).issubset(set(first["candidate_phrases"]))
    assert first["training_task_coverage_rate"] > 0


def test_task_coverage_selector_greedily_covers_uncovered_training_tasks():
    examples = _training_examples()
    result = _select_by_task_coverage(
        examples, max_depth=3, min_task_support=3, max_primitives=8
    )
    assert result["selection_trace"]
    assert result["training_task_coverage"] == max(
        step["total_training_tasks_covered"] for step in result["selection_trace"]
    )
    assert all(
        step["new_training_tasks_covered"] > 0
        for step in result["selection_trace"]
    )


def test_task_coverage_benchmark_keeps_heldout_tasks_out_of_selection():
    result = run(seeds=(101, 102), heldout_limit=12)
    assert result["protocol"]["heldout_never_used_for_selection"] is True
    assert len(result["per_seed"]) == 2
    assert all(row["baseline"]["heldout"] == 12 for row in result["per_seed"])
    assert all(row["task_coverage"]["heldout"] == 12 for row in result["per_seed"])
    assert all(row["utility_greedy"]["heldout"] == 12 for row in result["per_seed"])
    assert len(result["summary"]["paired_delta_seed_cluster_95_ci"]) == 2
