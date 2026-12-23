import pytest

from research.nra_event.benchmark_g2_demo_sensitivity import summarize_condition


def test_exact_motif_metrics_distinguish_recall_and_precision():
    rows = [
        {
            "seed": 1,
            "heldout_unique_programs": 204,
            "learned_library": {"m1": ["reverse", "add_one"], "m2": ["sort", "negate"], "m3": ["x", "y"]},
            "learned_motif_count": 3,
            "training_identifiability": {"training_tasks": 10, "exact_true_program_present_in_candidate_set": 8, "true_motif_prefix_present_in_candidate_set": 9, "true_motif_prefix_selected": 6, "exact_true_program_selected": 5, "mean_exact_fit_candidates_per_training_task": 12.0},
            "shared_library": {"exact_rate": 0.9},
            "baseline": {"exact_rate": 0.95},
        },
        {
            "seed": 2,
            "heldout_unique_programs": 204,
            "learned_library": {"m1": ["reverse", "add_one"], "m2": ["sort", "negate"]},
            "learned_motif_count": 2,
            "training_identifiability": {"training_tasks": 10, "exact_true_program_present_in_candidate_set": 7, "true_motif_prefix_present_in_candidate_set": 8, "true_motif_prefix_selected": 5, "exact_true_program_selected": 4, "mean_exact_fit_candidates_per_training_task": 14.0},
            "shared_library": {"exact_rate": 0.8},
            "baseline": {"exact_rate": 0.9},
        },
    ]
    result = summarize_condition(rows, 6, 1000)
    assert result["mean_exact_motif_recall"] > 0
    assert result["mean_exact_motif_precision"] > 0
    assert result["independent_seeds"] == 2
    assert result["library_minus_bfs_mean"] < 0


def test_identifiability_summary_separates_candidate_presence_from_selection():
    rows = [
        {"training_identifiability": {"training_tasks": 10, "exact_true_program_present_in_candidate_set": 8, "true_motif_prefix_present_in_candidate_set": 9, "true_motif_prefix_selected": 6, "exact_true_program_selected": 5, "mean_exact_fit_candidates_per_training_task": 12.0}},
        {"training_identifiability": {"training_tasks": 10, "exact_true_program_present_in_candidate_set": 6, "true_motif_prefix_present_in_candidate_set": 8, "true_motif_prefix_selected": 4, "exact_true_program_selected": 3, "mean_exact_fit_candidates_per_training_task": 14.0}},
    ]
    from research.nra_event.benchmark_g2_demo_sensitivity import summarize_training_identifiability
    result = summarize_training_identifiability([row["training_identifiability"] for row in rows])
    assert result["mean_exact_true_program_candidate_rate"] == 0.7
    assert result["mean_true_motif_candidate_rate"] == pytest.approx(0.85)
    assert result["mean_true_motif_selection_rate"] == 0.5
