from research.nra_event.benchmark_program_library_controls import (
    _matched_permutation_corpus,
    run,
)


def test_multiseed_library_control_is_reproducible_and_exact():
    kwargs = {
        "seeds": (11, 22),
        "train_tasks": 24,
        "held_out_tasks": 16,
    }
    first = run(**kwargs)
    second = run(**kwargs)
    assert first == second
    for condition in ("positive", "random_null", "matched_permutation"):
        assert first["summary"][condition]["exact_reconstruction_all_seeds"]
    assert len(first["per_seed"]) == 2


def test_benchmark_accounts_for_library_definition_cost():
    result = run(
        seeds=(7,),
        train_tasks=18,
        held_out_tasks=12,
    )
    for row in result["per_seed"]:
        for condition in ("positive", "random_null", "matched_permutation"):
            metrics = row[condition]
            assert metrics["total_model_cost"] == (
                metrics["encoded_tokens"] + metrics["library_definition_tokens"]
            )
            assert metrics["library_definition_tokens"] == sum(
                len(body) + 1 for body in metrics["library"].values()
            )
            assert metrics["net_token_savings"] == (
                metrics["raw_tokens"] - metrics["total_model_cost"]
            )


def test_matched_control_preserves_task_token_multisets_and_lengths():
    source = [
        ("reverse", "add_one", "negate", "sort"),
        ("sort", "unique", "rotate_left", "keep_even"),
        ("keep_even", "add_two", "reverse", "negate"),
    ]
    shuffled = _matched_permutation_corpus(source, seed=81)
    assert [len(row) for row in shuffled] == [len(row) for row in source]
    assert [sorted(row) for row in shuffled] == [sorted(row) for row in source]
