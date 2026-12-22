from research.nra_event.benchmark_contextual_bic_variance_sensitivity import run


def test_bic_variance_sensitivity_keeps_variants_paired_and_thresholds_monotone():
    result = run(
        tasks_per_family=2,
        seeds=(20261231, 20270101),
        train_size=120,
        validation_size=200,
    )
    assert result["protocol"]["same_train_and_validation_samples_for_both_variants"]
    assert result["protocol"]["candidate_logic_and_verifier_unchanged"]
    for family in result["families"]:
        assert sum(family["paired_comparison"][key] for key in (
            "both_proposed", "original_only", "variance_penalty_only", "neither_proposed"
        )) == 4
        for variant in family["variants"].values():
            counts = [item["accepted"] for item in variant["alpha_sensitivity"]]
            assert counts == sorted(counts, reverse=True)
