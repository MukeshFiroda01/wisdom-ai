import pytest

from research.nra_event.benchmark_g2_cross_task_utility_generalization import summarize


def _row(seed, base, library, saving):
    return {
        "seed": seed,
        "heldout_unique_programs": 204,
        "total_setup_wall_ms": 10.0,
        "baseline": {"exact_rate": base},
        "cross_task_utility": {
            "exact_rate": library,
            "end_to_end_wall_saving_fraction": saving,
            "break_even_reuses": 20,
        },
    }


def test_summary_uses_seed_level_bootstrap_and_separates_accuracy_from_cost():
    result = summarize([
        _row(1, 0.98, 0.96, -0.1),
        _row(2, 0.97, 0.95, -0.2),
    ], bootstrap_replicates=1000)
    assert result["seed_count"] == 2
    assert result["heldout_unique_programs"] == 204
    assert result["cross_task_utility_mean_exact_rate"] == 0.955
    assert result["paired_exact_delta_mean"] == pytest.approx(-0.02)
    assert result["mean_end_to_end_cost_saving_fraction"] == pytest.approx(-0.15)
    assert result["seeds_at_or_above_95_percent"] == 2


def test_heldout_motif_coverage_separates_candidate_pool_from_selection():
    from research.nra_event.benchmark_g2_cross_task_utility_generalization import _heldout_motif_coverage

    result = _heldout_motif_coverage(
        [("a", "b", "c"), ("a", "d", "e"), ("x", "y", "z")],
        [("a", "b"), ("d", "e"), ("x", "y")],
        [("a", "b")],
    )
    assert result["programs_with_candidate_pool_hit"] == 3
    assert result["programs_with_selected_library_hit"] == 1
    assert result["candidate_pool_coverage_rate"] == 1.0
    assert result["selected_library_coverage_rate"] == pytest.approx(1 / 3)



def test_motif_recall_exposes_one_hit_program_with_many_uncovered_motifs():
    from research.nra_event.benchmark_g2_cross_task_utility_generalization import _heldout_motif_coverage

    result = _heldout_motif_coverage(
        [("a", "b", "c", "d", "e")],
        [("a", "b")],
        [("a", "b")],
    )
    # The coarse any-hit metric says covered, while motif recall correctly
    # reports that only one of four distinct adjacent motifs is available.
    assert result["candidate_pool_coverage_rate"] == 1.0
    assert result["selected_library_coverage_rate"] == 1.0
    assert result["candidate_occurrence_weighted_motif_recall"] == pytest.approx(0.25)
    assert result["selected_occurrence_weighted_motif_recall"] == pytest.approx(0.25)
    assert result["candidate_unique_motif_recall"] == pytest.approx(0.25)
    assert result["selected_unique_motif_recall"] == pytest.approx(0.25)
    assert result["per_program"][0]["selected_unique_motif_fraction"] == pytest.approx(0.25)
