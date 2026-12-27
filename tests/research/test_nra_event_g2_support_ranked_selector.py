from research.nra_event.benchmark_g2_support_ranked_selector import (
    _select_by_training_support,
    run,
)


def test_support_selector_uses_only_training_candidate_support():
    examples = [
        [((0, 1), (2, 1)), ((1, 2), (3, 2))],
        [((0, 1), (2, 1)), ((1, 2), (3, 2))],
        [((0, 1), (2, 1)), ((1, 2), (3, 2))],
    ]
    result = _select_by_training_support(examples, max_depth=2, min_task_support=1, max_primitives=1)
    assert result["selected_phrases"]
    assert result["selected_phrases"][0] in result["candidate_phrases"]
    assert result["selected_phrases"][0] == tuple(result["selected_phrases"][0])


def test_support_ranked_benchmark_is_paired_and_keeps_heldout_out_of_selection():
    result = run(seeds=(101, 102), heldout_limit=12)
    assert result["protocol"]["heldout_never_used_for_selection"] is True
    assert len(result["per_seed"]) == 2
    assert all(row["baseline"]["heldout"] == 12 for row in result["per_seed"])
    assert all(row["support_ranked"]["heldout"] == 12 for row in result["per_seed"])
    assert all(row["utility_greedy"]["heldout"] == 12 for row in result["per_seed"])
    assert "paired_delta_support_minus_utility_greedy" in result["summary"]
    assert 0.0 <= result["summary"]["support_ranked_mean_exact_rate"] <= 1.0
    assert 0.0 <= result["summary"]["utility_greedy_mean_exact_rate"] <= 1.0
    assert len(result["summary"]["support_minus_utility_seed_cluster_95_ci"]) == 2



def test_support_ranking_uses_distinct_task_counts_and_stable_lexical_ties():
    one_task = [
        ((0, 1), (2, 1)),
        ((1, 2), (3, 2)),
        ((0, 1), (2, 1)),
    ]
    examples = [one_task, list(one_task), list(one_task)]
    result = _select_by_training_support(
        examples,
        max_depth=2,
        min_task_support=1,
        max_primitives=8,
    )
    support = result["support"]
    assert support
    assert all(1 <= count <= len(examples) for count in support.values())
    expected = sorted(
        result["candidate_phrases"],
        key=lambda phrase: (-support["/".join(phrase)], tuple(phrase)),
    )[:8]
    assert result["selected_phrases"] == expected
