from research.nra_event.benchmark_program_library_controls import run


def test_multiseed_library_control_is_reproducible_and_exact():
    kwargs = {
        "seeds": (11, 22),
        "train_tasks": 24,
        "held_out_tasks": 16,
    }
    first = run(**kwargs)
    second = run(**kwargs)
    assert first == second
    assert first["summary"]["positive"]["exact_reconstruction_all_seeds"]
    assert first["summary"]["random_null"]["exact_reconstruction_all_seeds"]
    assert len(first["per_seed"]) == 2


def test_benchmark_accounts_for_library_definition_cost():
    result = run(
        seeds=(7,),
        train_tasks=18,
        held_out_tasks=12,
    )
    for row in result["per_seed"]:
        for condition in ("positive", "random_null"):
            metrics = row[condition]
            assert metrics["total_model_cost"] == (
                metrics["encoded_tokens"] + metrics["library_definition_tokens"]
            )
            assert metrics["net_token_savings"] == (
                metrics["raw_tokens"] - metrics["total_model_cost"]
            )
