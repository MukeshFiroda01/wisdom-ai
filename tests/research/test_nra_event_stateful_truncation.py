from research.nra_event.benchmark_stateful_truncation import run


def test_truncation_benchmark_is_paired_and_reports_partial_observations():
    result = run(
        tasks=1, seeds=(31, 32), state_sizes=(3,), budgets=(2,),
        max_prefix_lengths=(2, 4), train_episodes=2,
        train_length=4, test_sequences=3,
    )
    config = result["configuration"]
    assert config["evaluation"].startswith("training episodes are randomly prefix-truncated")
    assert len(result["runs"]) == 2 * 1 * 2 * 1 * 3
    assert {row["learner"] for row in result["runs"]} == {
        "prefix_tree", "state_merging", "edsm_mealy"
    }
    assert all(row["observed_events"] >= 2 for row in result["runs"])
    assert {row["prefix_cap"] for row in result["runs"]} == {2, 4}
    assert all(row["valid_seed_count"] == 2 for row in result["aggregate"])


def test_truncation_rejects_invalid_configurations():
    import pytest
    with pytest.raises(ValueError):
        run(tasks=0)
    with pytest.raises(ValueError):
        run(tasks=1, budgets=(3,), train_episodes=2)
    with pytest.raises(ValueError):
        run(tasks=1, max_prefix_lengths=(9,), train_length=8)
