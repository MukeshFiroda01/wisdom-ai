from research.nra_event.benchmark_g2_demo_sensitivity import summarize_condition


def test_exact_motif_metrics_distinguish_recall_and_precision():
    rows = [
        {
            "seed": 1,
            "heldout_unique_programs": 204,
            "learned_library": {"m1": ["reverse", "add_one"], "m2": ["sort", "negate"], "m3": ["x", "y"]},
            "learned_motif_count": 3,
            "shared_library": {"exact_rate": 0.9},
            "baseline": {"exact_rate": 0.95},
        },
        {
            "seed": 2,
            "heldout_unique_programs": 204,
            "learned_library": {"m1": ["reverse", "add_one"], "m2": ["sort", "negate"]},
            "learned_motif_count": 2,
            "shared_library": {"exact_rate": 0.8},
            "baseline": {"exact_rate": 0.9},
        },
    ]
    result = summarize_condition(rows, 6, 1000)
    assert result["mean_exact_motif_recall"] > 0
    assert result["mean_exact_motif_precision"] > 0
    assert result["independent_seeds"] == 2
    assert result["library_minus_bfs_mean"] < 0
