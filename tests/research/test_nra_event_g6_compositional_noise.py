from research.nra_event.benchmark_g6_compositional_noise import _flip_binary_trace, _flip_encoded_trace, run


def test_noise_flip_helpers_preserve_input_and_output_alphabet():
    import random
    binary = ((0, 1, 0), (0, 1, 1))
    encoded = ((0, 1, 0), (0, 1, 2))
    assert _flip_binary_trace(binary, random.Random(1), 0.0) == binary
    assert _flip_encoded_trace(encoded, random.Random(1), 0.0) == encoded
    noisy = _flip_encoded_trace(encoded, random.Random(2), 1.0)
    assert noisy[0] == encoded[0]
    assert all(value in (0, 1, 2, 3) for value in noisy[1])


def test_g6_composition_noise_protocol_reports_clean_advantage_and_retention():
    result = run(seeds=(101, 102, 103, 104, 105, 106, 107, 108, 109, 110))
    assert result["protocol"]["primary_metric"] == "exact composed-task rate"
    assert result["protocol"]["component_training_episode_count_total"] == 128
    assert result["protocol"]["direct_training_episode_count_total"] == 128
    assert result["protocol"]["component_supervised_output_bits_total"] == 1536
    assert result["protocol"]["direct_supervised_output_bits_total"] == 3072
    assert result["protocol"]["direct_final_only_supervised_output_bits_total"] == 1536
    assert result["protocol"]["direct_final_only_to_component_supervised_output_bit_ratio"] == 1.0
    assert result["protocol"]["direct_to_component_supervised_output_bit_ratio"] == 2.0
    assert "not claimed to be bit-budget matched" in result["protocol"]["budget_interpretation"]
    assert "raw output-bit budgets are not matched" in result["protocol"]["comparison"]
    assert "direct_edsm_equal_supervision" not in str(result)
    assert "direct_edsm" in result["per_seed"][0]["conditions"][0]
    assert set(result["summaries"]) == {"0.01", "0.05", "0.1"}
    assert set(result["bit_budget_matched_direct_final_only_summaries"]) == {"0.01", "0.05", "0.1"}
    assert all(row["comparator"] == "direct EDSM trained only on final output bits" for row in result["bit_budget_matched_direct_final_only_summaries"].values())
    assert all(row["seed_count"] == 10 for row in result["summaries"].values())
    assert all("threshold_pass" in row for row in result["summaries"].values())
    assert all("threshold_pass" in row for row in result["bit_budget_matched_direct_final_only_summaries"].values())
    assert result["gate_acceptance"]["overall_threshold_pass"] == (
        result["gate_acceptance"]["unmatched_direct_comparator_all_noise_levels"]
        and result["gate_acceptance"]["bit_budget_matched_direct_comparator_all_noise_levels"]
    )
    assert result["gate_acceptance"]["required_lower_95_retention_bound"] == 0.80
    assert all(row["train_sequence_length"] == row["heldout_length"] == 12 for seed in result["per_seed"] for row in seed["split_audit"].values())
    assert all(row["component_train_test_overlap"] == 0 for seed in result["per_seed"] for row in seed["split_audit"].values())
    assert all(row["direct_train_test_overlap"] == 0 for seed in result["per_seed"] for row in seed["split_audit"].values())
    assert all(row["component_unique_train_sequences"] >= 16 for seed in result["per_seed"] for row in seed["split_audit"].values())
    assert all(row["direct_unique_train_sequences"] == 8 for seed in result["per_seed"] for row in seed["split_audit"].values())
    assert all(row["heldout_unique_sequences"] == 100 for seed in result["per_seed"] for row in seed["split_audit"].values())


def test_prefix_majority_denoiser_resolves_repeated_context_label_conflicts():
    from research.nra_event.stateful_noise_tolerant import (
        prefix_majority_denoise,
        discover_noise_tolerant_primitive,
    )
    from research.nra_event.stateful_primitives import discover_stateful_primitive

    examples = [
        ((0, 1, 0), (0, 1, 0)),
        ((0, 1, 1), (0, 1, 1)),
        ((0, 1, 0), (1, 1, 0)),
        ((0, 1, 1), (0, 1, 1)),
    ]
    # The original learner rejects the contradictory first transition.
    assert discover_stateful_primitive(examples) is None
    cleaned = prefix_majority_denoise(examples)
    assert len(cleaned) == len(examples)
    assert all(len(events) == len(outputs) for events, outputs in cleaned)
    model = discover_noise_tolerant_primitive(examples)
    assert model is not None
    assert model.apply((0, 1, 0)) == (0, 1, 0)


def test_prefix_majority_denoiser_is_deterministic_and_does_not_mutate_inputs():
    from research.nra_event.stateful_noise_tolerant import prefix_majority_denoise

    examples = [([0, 1], [0, 1]), ([0, 1], [1, 1])]
    before = [([*events], [*outputs]) for events, outputs in examples]
    first = prefix_majority_denoise(examples)
    second = prefix_majority_denoise(examples)
    assert first == second
    assert examples == before


def test_prefix_majority_edsm_variant_is_separate_and_handles_repeated_context_conflicts():
    from research.nra_event.stateful_noise_tolerant_edsm import (
        discover_noise_tolerant_edsm,
    )
    from research.nra_event.stateful_edsm import discover_edsm_mealy

    examples = [
        ((0, 1, 0), (0, 1, 0)),
        ((0, 1, 1), (0, 1, 1)),
        ((0, 1, 0), (1, 1, 0)),
        ((0, 1, 1), (0, 1, 1)),
    ]
    assert discover_edsm_mealy(examples) is None
    model = discover_noise_tolerant_edsm(examples)
    assert model is not None
    assert model.apply((0, 1, 0)) == (0, 1, 0)
