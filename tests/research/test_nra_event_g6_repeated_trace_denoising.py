import pytest

from research.nra_event.benchmark_g6_repeated_trace_denoising import (
    _seed_run,
    summarize,
)


def _row(seed, exact):
    conditions = []
    for rate in (0.0, 0.01, 0.05, 0.10):
        for dataset in ("random_independent_raw", "repeated_raw", "repeated_majority_denoised"):
            for learner in ("prefix_tree", "state_merging", "edsm_mealy"):
                conditions.append({
                    "noise_rate": rate, "dataset": dataset, "learner": learner,
                    "mean_exact_rate": exact, "mean_defined_rate": exact,
                    "fit_rejections": 0, "median_learned_states": 4, "tasks": 2,
                })
    return {
        "seed": seed, "tasks": 2, "heldout_sequences_per_task": 5,
        "training_episodes_per_method": 16, "training_event_symbols_per_method": 128,
        "conditions": conditions,
    }


def test_summary_reports_seed_bootstrap_accuracy_and_retention():
    result = summarize([_row(1, 0.9), _row(2, 0.9)], bootstrap_replicates=1000)
    assert result["seed_count"] == 2
    assert result["training_episodes_per_method"] == 16
    assert result["training_event_symbols_per_method"] == 128
    assert result["accuracy_by_condition"]["repeated_majority_denoised|edsm_mealy|0.01"]["mean_exact_rate"] == pytest.approx(0.9)


def test_small_seed_run_preserves_equal_episode_budget():
    result = _seed_run(1234, tasks=1, heldout_count=5)
    assert result["training_episodes_per_method"] == 16
    assert result["training_event_symbols_per_method"] == 128
    assert len(result["conditions"]) == 36
    assert all(row["tasks"] == 1 for row in result["conditions"])
