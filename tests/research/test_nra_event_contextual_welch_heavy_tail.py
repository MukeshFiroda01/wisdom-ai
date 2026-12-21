import pytest

from research.nra_event.benchmark_contextual_welch_heavy_tail import run


def test_heavy_tail_verifier_audit_accounts_for_proposals_and_verification():
    result = run(
        tasks_per_family=3,
        seeds=(20261231,),
        train_size=120,
        validation_size=200,
    )
    assert result["alpha_predeclared"] == 0.05
    assert result["noise_distribution"] == "standardized Student-t, df=3"
    assert {row["family"] for row in result["families"]} == {
        "true_switch", "variance_only", "variance_distinct_correlated"
    }
    for row in result["families"]:
        assert row["candidate_proposed"] + row["discovery_abstained"] == 3
        assert row["p_values_tested"] + row["p_values_unavailable"] == row["candidate_proposed"]
        assert row["verifier_accepted"] <= row["p_values_tested"]
        if row["candidate_proposed"]:
            assert 0.0 <= row["verifier_acceptance_rate_among_proposed"] <= 1.0
        assert len(row["per_seed"]) == 1


def test_heavy_tail_verifier_audit_rejects_duplicate_seeds():
    with pytest.raises(ValueError, match="unique seeds"):
        run(tasks_per_family=1, seeds=(7, 7))
