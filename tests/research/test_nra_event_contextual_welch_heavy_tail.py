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
        assert sum(row["discovery_abstention_reasons"].values()) == row["discovery_abstained"]
        assert all(reason != "accepted" for reason in row["discovery_abstention_reasons"])
        assert row["p_values_tested"] + row["p_values_unavailable"] == row["candidate_proposed"]
        assert row["verifier_accepted"] <= row["p_values_tested"]
        if row["candidate_proposed"]:
            assert 0.0 <= row["verifier_acceptance_rate_among_proposed"] <= 1.0
        assert len(row["per_seed"]) == 1
        assert sum(row["per_seed"][0]["discovery_abstention_reasons"].values()) == row["per_seed"][0]["discovery_abstained"]


def test_heavy_tail_verifier_audit_rejects_duplicate_seeds():
    with pytest.raises(ValueError, match="unique seeds"):
        run(tasks_per_family=1, seeds=(7, 7))


def test_heavy_tail_alpha_sensitivity_is_monotone_and_explicitly_calibrated():
    from research.nra_event.benchmark_contextual_welch_heavy_tail import ALPHA_SENSITIVITY

    result = run(
        tasks_per_family=2,
        seeds=(20261231,),
        train_size=120,
        validation_size=200,
    )
    assert ALPHA_SENSITIVITY == (0.05, 0.02, 0.01, 0.005, 0.001, 0.0005, 0.0001)
    for row in result["families"]:
        sensitivity = row["alpha_sensitivity"]
        assert [item["alpha"] for item in sensitivity] == list(ALPHA_SENSITIVITY)
        counts = [item["accepted"] for item in sensitivity]
        assert counts == sorted(counts, reverse=True)
        assert all(item["tested"] == row["p_values_tested"] for item in sensitivity)
        assert all(item["wilson_95"] is not None for item in sensitivity if item["tested"])



def test_full_mechanism_metric_checks_gate_threshold_support_and_coefficients():
    from types import SimpleNamespace

    from research.nra_event.benchmark_contextual_welch_heavy_tail import (
        _matches_known_true_switch,
    )

    def rule(features, coefficients):
        return SimpleNamespace(features=features, coefficients=coefficients)

    candidate = SimpleNamespace(
        context_feature=0,
        threshold=0.04,
        lower=SimpleNamespace(outputs=(rule((1, 3), (1.19, 2.02, -0.49)),)),
        upper=SimpleNamespace(outputs=(rule((2, 4), (-0.71, -1.48, 0.79)),)),
    )
    assert _matches_known_true_switch(candidate)

    wrong_support = SimpleNamespace(
        context_feature=0,
        threshold=0.04,
        lower=SimpleNamespace(outputs=(rule((1, 2), (1.2, 2.0, -0.5)),)),
        upper=SimpleNamespace(outputs=(rule((2, 4), (-0.7, -1.5, 0.8)),)),
    )
    assert not _matches_known_true_switch(wrong_support)

    wrong_threshold = SimpleNamespace(
        context_feature=0,
        threshold=0.11,
        lower=SimpleNamespace(outputs=(rule((1, 3), (1.2, 2.0, -0.5)),)),
        upper=SimpleNamespace(outputs=(rule((2, 4), (-0.7, -1.5, 0.8)),)),
    )
    assert not _matches_known_true_switch(wrong_threshold)


    wrong_coefficients = SimpleNamespace(
        context_feature=0,
        threshold=0.04,
        lower=SimpleNamespace(outputs=(rule((1, 3), (1.2, 2.0, -0.5)),)),
        upper=SimpleNamespace(outputs=(rule((2, 4), (-0.7, -1.2, 0.8)),)),
    )
    assert not _matches_known_true_switch(wrong_coefficients)


def test_full_mechanism_metric_rejects_non_finite_threshold():
    from types import SimpleNamespace

    from research.nra_event.benchmark_contextual_welch_heavy_tail import (
        _matches_known_true_switch,
    )

    def rule(features, coefficients):
        return SimpleNamespace(features=features, coefficients=coefficients)

    candidate = SimpleNamespace(
        context_feature=0,
        threshold=float("nan"),
        lower=SimpleNamespace(outputs=(rule((1, 3), (1.2, 2.0, -0.5)),)),
        upper=SimpleNamespace(outputs=(rule((2, 4), (-0.7, -1.5, 0.8)),)),
    )
    assert not _matches_known_true_switch(candidate)


def test_global_ambiguity_fallback_is_reported_separately_from_strict_metrics():
    result = run(
        tasks_per_family=4,
        seeds=(20261231, 20270101),
        train_size=120,
        validation_size=200,
    )
    for family in result["families"]:
        fallback = family["global_ambiguity_fallback"]
        assert fallback["attempted"] <= family["discovery_abstention_reasons"].get("global_fit_failed", 0)
        assert fallback["candidate_proposed"] <= fallback["attempted"]
        assert fallback["p_values_tested"] + fallback["p_values_unavailable"] == fallback["candidate_proposed"]
        counts = [item["accepted"] for item in fallback["alpha_sensitivity"]]
        assert counts == sorted(counts, reverse=True)
        assert fallback["verifier_accepted_at_predeclared_alpha"] <= fallback["p_values_tested"]
