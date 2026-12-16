from research.nra_event.benchmark_shared_mechanism_discovery import run


def test_shared_mechanism_benchmark_is_reproducible_and_reports_controls():
    first = run(seed=71, train_examples=6)
    second = run(seed=71, train_examples=6)
    assert first == second
    assert first["training_tasks_synthesized"] == first["training_tasks"]
    assert first["heldout_compositions"] == 6
    assert set(first["baseline"]) == {"solved", "heldout_exact", "mean_candidates"}
    assert set(first["shared_library"]) == {"solved", "heldout_exact", "mean_candidates"}
    assert len(first["heldout_details"]) == 6


def test_shared_mechanism_benchmark_never_claims_open_ended_discovery():
    result = run(seed=73, train_examples=6)
    assert "DSL is supplied" in result["interpretation"]
    assert result["operator_vocabulary_size"] == 9
