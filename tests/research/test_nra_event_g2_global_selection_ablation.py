import pytest

from research.nra_event.benchmark_g2_global_selection_ablation import summarize


def test_selector_summary_keeps_bfs_phrase_and_primitive_budgets_separate():
    rows = []
    for offset in (0.0, 0.01):
        rows.append({
            "heldout": {
                "bfs": {"exact_rate": 0.99 - offset, "mean_search_nodes": 160.0},
                "phrase": {"exact_rate": 0.86, "mean_search_nodes": 220.0},
                "global_8": {"exact_rate": 0.72, "mean_search_nodes": 154.0},
                "global_16": {"exact_rate": 0.80, "mean_search_nodes": 160.0},
                "global_34": {"exact_rate": 0.88, "mean_search_nodes": 170.0},
            },
            "exact_true_program_candidate_rate": 1.0,
            "true_motif_candidate_rate": 1.0,
            "phrase_selector_true_motif_rate": 0.25,
            "phrase_selector_exact_program_rate": 0.20,
            "phrase_discovery_elapsed_ms": 100.0,
            "phrase_library_size": 18,
            "global_selection_by_budget": {
                "8": {"true_motif_selection_rate": 0.20, "exact_program_selection_rate": 0.10,
                      "selection_elapsed_ms": 30.0, "library_build_elapsed_ms": 20.0,
                      "elapsed_ms": 50.0, "candidate_evaluations": 1000, "library_size": 8,
                      "library_definition_tokens": 30, "global_total_elapsed_ms": 150},
                "16": {"true_motif_selection_rate": 0.40, "exact_program_selection_rate": 0.20,
                       "selection_elapsed_ms": 35.0, "library_build_elapsed_ms": 25.0,
                       "elapsed_ms": 60.0, "candidate_evaluations": 1100, "library_size": 16,
                       "library_definition_tokens": 50, "global_total_elapsed_ms": 160},
                "34": {"true_motif_selection_rate": 0.60, "exact_program_selection_rate": 0.30,
                       "selection_elapsed_ms": 40.0, "library_build_elapsed_ms": 30.0,
                       "elapsed_ms": 70.0, "candidate_evaluations": 1200, "library_size": 24,
                       "library_definition_tokens": 70, "global_total_elapsed_ms": 170},
            },
        })
    result = summarize(rows, bootstrap_replicates=1000)
    assert result["global_8"]["mean_exact_rate"] < result["global_16"]["mean_exact_rate"]
    assert result["global_16"]["mean_exact_rate"] < result["global_34"]["mean_exact_rate"]
    assert result["bfs"]["mean_exact_rate"] > result["global_34"]["mean_exact_rate"]
    assert result["global_selection_by_budget"]["34"]["library_size"] == pytest.approx(24)
    assert result["global_selection_by_budget"]["34"]["global_total_elapsed_ms"] == pytest.approx(170.0)
