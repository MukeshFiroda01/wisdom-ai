from research.nra_event.benchmark_shared_mechanism_multiseed import run


def test_multiseed_shared_mechanism_is_reproducible():
    kwargs = {"seeds": (20261217, 20261218), "train_examples": 6}
    first = run(**kwargs)
    second = run(**kwargs)
    assert first == second
    assert first["summary"]["seed_count"] == 2
    assert first["summary"]["heldout_total"] == 12


def test_paired_metrics_and_library_cost_are_consistent():
    result = run(seeds=(20261219,), train_examples=6)
    row = result["per_seed"][0]
    assert row["paired_exact_delta"] == row["library_exact"] - row["baseline_exact"]
    assert row["library_primitive_count"] >= 0
    assert row["library_definition_tokens_with_declarations"] >= row["library_primitive_count"]
    assert result["summary"]["seeds_library_better"] + result["summary"]["seeds_tied"] + result["summary"]["seeds_library_worse"] == 1
