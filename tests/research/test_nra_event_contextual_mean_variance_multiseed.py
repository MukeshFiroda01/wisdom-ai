from research.nra_event.benchmark_contextual_mean_variance_multiseed import run_seeds


def test_multiseed_benchmark_keeps_seed_results_separate():
    result = run_seeds(
        tasks=2,
        seeds=(3, 4),
        train_size=100,
        validation_size=50,
        test_size=50,
    )
    assert result["seeds"] == [3, 4]
    assert len(result["results_by_seed"]) == 2
    assert [row["seed"] for row in result["results_by_seed"]] == [3, 4]
    assert "No pooled estimate" in result["aggregation_policy"]
