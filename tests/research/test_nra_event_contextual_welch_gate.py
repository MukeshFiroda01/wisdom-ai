from research.nra_event.benchmark_contextual_welch_gate import run


def test_contextual_welch_gate_comparison_smoke():
    result = run(
        tasks_per_family=3,
        seeds=1,
        train_size=100,
        validation_size=100,
        test_size=100,
    )
    assert result["seeds"] == 1
    assert {row["family"] for row in result["results"]} == {
        "true_switch", "variance_only"
    }
    for row in result["results"]:
        assert row["candidate_proposed"] + row["discovery_abstained"] == 3
        assert 0 <= row["welch_residual_mean_gate_accepted"] <= row["candidate_proposed"]
