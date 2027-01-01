from research.nra_event.benchmark_contextual_alternative_nulls import FAMILIES, run


def test_alternative_null_audit_accounts_for_every_task_and_keeps_primary_holdout():
    result = run(tasks_per_family=2, seeds=(20261231, 20270101),
                 train_size=120, validation_size=200, noise=0.04)
    assert result["protocol"]["candidate_selection_uses_training_only"]
    assert result["protocol"]["primary_verification_uses_independent_validation"]
    assert result["protocol"]["train_reuse_is_invalid_selection_bias_diagnostic_only"]
    assert len(result["results"]) == len(FAMILIES)
    strict_nulls = {"homoskedastic_correlated", "heteroskedastic_independent",
                    "heteroskedastic_correlated", "heavy_tail_contamination",
                    "high_dimensional_selection"}
    for family in result["results"]:
        assert family["is_null_control"] == (family["family"] in strict_nulls)
        assert family["is_smooth_non_switch_alternative"] == (family["family"] == "smooth_nonlinear")
        for seed_row in family["per_seed"]:
            assert len(seed_row["candidate_p_values"]) == seed_row["tested"]
        assert family["tasks_requested"] == 4
        assert family["candidate_proposed"] + family["discovery_abstained"] == 4
        assert family["independent_verifier_accepts"] <= family["p_values_tested"]
        assert family["invalid_train_reuse_accepts"] <= family["invalid_train_reuse_tested"]


def test_family_filter_runs_one_predeclared_family_without_changing_protocol():
    result = run(tasks_per_family=2, seeds=(20261231,), train_size=120,
                 validation_size=200, families=("heteroskedastic_independent",))
    assert result["protocol"]["families"] == ["heteroskedastic_independent"]
    assert len(result["results"]) == 1
    assert result["results"][0]["family"] == "heteroskedastic_independent"
    assert result["results"][0]["tasks_requested"] == 2


def test_family_filter_rejects_unknown_or_duplicate_families():
    import pytest
    with pytest.raises(ValueError, match="families"):
        run(tasks_per_family=1, seeds=(1,), train_size=60, validation_size=40,
            families=("not_a_family",))
    with pytest.raises(ValueError, match="families"):
        run(tasks_per_family=1, seeds=(1,), train_size=60, validation_size=40,
            families=("true_switch", "true_switch"))
