import pytest

from research.nra_event.benchmark_g2_global_selection_ablation import summarize


def test_selector_summary_keeps_bfs_and_both_library_methods_separate():
    rows = []
    for seed, offset in ((1, 0.0), (2, 0.01)):
        rows.append({
            "heldout": {
                "bfs": {"exact_rate": 0.99 - offset, "mean_search_nodes": 160.0},
                "phrase": {"exact_rate": 0.86, "mean_search_nodes": 220.0},
                "global": {"exact_rate": 0.92 + offset, "mean_search_nodes": 180.0},
            },
            "exact_true_program_candidate_rate": 1.0,
            "true_motif_candidate_rate": 1.0,
            "phrase_selector_true_motif_rate": 0.25,
            "global_selector_true_motif_rate": 0.7,
            "phrase_discovery_elapsed_ms": 100.0,
            "global_selection_elapsed_ms": 50.0,
            "global_selection_candidate_evaluations": 1000,
            "phrase_library_size": 18,
            "global_library_size": 8,
        })
    result = summarize(rows, bootstrap_replicates=1000)
    assert result["global"]["mean_exact_rate"] > result["phrase"]["mean_exact_rate"]
    assert result["bfs"]["mean_exact_rate"] > result["global"]["mean_exact_rate"]
    assert result["global_selector_true_motif_rate"] == pytest.approx(0.7)
