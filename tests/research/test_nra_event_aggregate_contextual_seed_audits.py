"""Tests for strict G1 sharded-artifact aggregation."""
import pytest

from research.nra_event.aggregate_contextual_seed_audits import aggregate_records


def _record(seed, true_accept=2, null_accept=1):
    def family(name, accepted, proposed):
        return {
            "family": name,
            "tasks_requested": 4,
            "candidate_proposed": proposed,
            "discovery_abstained": 4 - proposed,
            "p_values_tested": proposed,
            "p_values_unavailable": 0,
            "verifier_accepted": accepted,
            "full_mechanism_matches": accepted if name == "true_switch" else 0,
            "full_mechanism_recovered_after_verifier": accepted if name == "true_switch" else 0,
        }
    return {
        "seeds": [seed],
        "families": [
            family("true_switch", true_accept, 3),
            family("variance_only", null_accept, 3),
            family("variance_distinct_correlated", null_accept, 3),
        ],
    }


def test_aggregator_reports_pooled_and_seed_cluster_rates():
    records = [_record(1), _record(2, true_accept=3, null_accept=0)]
    result = aggregate_records(
        records, expected_seeds=(1, 2), bootstrap_replicates=1000, bootstrap_seed=9
    )
    true = result["families"]["true_switch_full_recovery"]
    null = result["families"]["combined_null_false_acceptance"]
    assert result["seed_count"] == 2
    assert true["pooled_numerator"] == 5
    assert true["pooled_denominator"] == 8
    assert true["pooled_rate"] == pytest.approx(5 / 8)
    assert len(true["seed_cluster_bootstrap_95_ci"]) == 2
    assert null["pooled_numerator"] == 2
    assert null["pooled_denominator"] == 12


def test_aggregator_rejects_missing_seed_artifacts():
    with pytest.raises(ValueError, match="seed coverage mismatch"):
        aggregate_records(
            [_record(1)], expected_seeds=(1, 2), bootstrap_replicates=1000
        )


def test_aggregator_rejects_duplicate_seed_artifacts():
    with pytest.raises(ValueError, match="duplicate seed"):
        aggregate_records(
            [_record(1), _record(1)], expected_seeds=(1,), bootstrap_replicates=1000
        )


def test_aggregator_rejects_incomplete_family_set():
    row = _record(1)
    row["families"] = row["families"][:2]
    with pytest.raises(ValueError, match="family set"):
        aggregate_records([row], expected_seeds=(1,), bootstrap_replicates=1000)
