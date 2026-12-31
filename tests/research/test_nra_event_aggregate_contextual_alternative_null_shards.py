"""Tests for strict family/seed aggregation of G1 alternative-null shards."""
import json

import pytest

from research.nra_event.aggregate_contextual_alternative_null_shards import (
    EXPECTED_SEEDS,
    FAMILIES,
    aggregate,
)


def _artifact(seed, family, accepted=1, *, proposed=10, abstained=10, tested=10, unavailable=0):
    row = {
        "seed": seed,
        "proposed": proposed,
        "abstained": abstained,
        "tested": tested,
        "unavailable": unavailable,
        "accepted": accepted,
        "train_reuse_tested": 10,
        "train_reuse_accepted": 5,
    }
    return {
        "protocol": {
            "seeds": [seed],
            "families": [family],
            "tasks_per_family_per_seed": 20,
            "train_size": 500,
            "validation_size": 2000,
            "alpha_predeclared": 0.05,
            "noise_scale": 0.04,
            "max_features": 2,
            "minimum_improvement_bic": 6.0,
            "candidate_selection_uses_training_only": True,
            "primary_verification_uses_independent_validation": True,
            "train_reuse_is_invalid_selection_bias_diagnostic_only": True,
            "correlation_x0_x5": 0.95,
            "correlation_x1_x6": 0.90,
            "feature_count_by_family": {family: (64 if family == "wide_null_selection" else 12)},
            "no_frozen_threshold_or_gate_floor_changed": True,
        },
        "results": [{
            "family": family,
            "tasks_requested": 20,
            "per_seed": [row],
        }],
    }


def _write_all(tmp_path):
    paths = []
    for seed in EXPECTED_SEEDS:
        for family in FAMILIES:
            path = tmp_path / f"{seed}-{family}.json"
            path.write_text(json.dumps(_artifact(seed, family)), encoding="utf-8")
            paths.append(path)
    return paths


def test_aggregator_requires_all_240_shards_and_reports_seed_bootstrap(tmp_path):
    result = aggregate(_write_all(tmp_path), bootstrap_replicates=1000)
    assert result["shard_count"] == 240
    assert result["combined_nulls"]["tasks_requested"] == 4200
    assert result["combined_nulls"]["independent_verifier_accepts"] == 210
    assert len(result["combined_nulls"]["seed_cluster_bootstrap_95_ci"]) == 2
    assert result["true_switch"]["tasks_requested"] == 600


def test_aggregator_reports_false_acceptance_intervals_with_abstentions_in_denominator(tmp_path):
    paths = _write_all(tmp_path)
    result = aggregate(paths, bootstrap_replicates=1000)
    summary = result["combined_nulls"]
    assert summary["verifier_acceptance_rate_among_requested_pooled"] == pytest.approx(210 / 4200)
    assert len(summary["seed_cluster_bootstrap_95_ci_among_requested"]) == 2
    assert len(summary["seed_cluster_bootstrap_95_ci_among_proposed"]) == 2
    assert len(summary["seed_cluster_bootstrap_95_ci"]) == 2
    assert summary["seeds_with_tested_proposals"] == 30


def test_aggregator_does_not_crash_when_one_seed_abstains_on_every_task(tmp_path):
    paths = _write_all(tmp_path)
    first = paths[0]
    data = json.loads(first.read_text(encoding="utf-8"))
    row = data["results"][0]["per_seed"][0]
    row.update({"proposed": 0, "abstained": 20, "tested": 0, "unavailable": 0, "accepted": 0, "train_reuse_tested": 0, "train_reuse_accepted": 0})
    first.write_text(json.dumps(data), encoding="utf-8")
    result = aggregate(paths, bootstrap_replicates=1000)
    summary = result["family_results"][FAMILIES[0]]
    assert summary["seeds_with_tested_proposals"] == 29
    assert summary["verifier_acceptance_rate_among_requested_pooled"] == pytest.approx(29 / 600)
    assert len(summary["seed_cluster_bootstrap_95_ci_among_requested"]) == 2
    assert summary["seed_cluster_bootstrap_valid_fraction_among_tested"] >= 0.95


def test_aggregator_rejects_missing_shards(tmp_path):
    paths = _write_all(tmp_path)
    with pytest.raises(ValueError, match="coverage mismatch"):
        aggregate(paths[:-1], bootstrap_replicates=1000)


def test_aggregator_rejects_duplicate_shards(tmp_path):
    paths = _write_all(tmp_path)
    with pytest.raises(ValueError, match="duplicate shard"):
        aggregate(paths + [paths[0]], bootstrap_replicates=1000)


def test_aggregator_rejects_verifier_counts_above_proposal_denominator(tmp_path):
    paths = _write_all(tmp_path)
    data = json.loads(paths[0].read_text(encoding="utf-8"))
    data["results"][0]["per_seed"][0]["tested"] = 11
    data["results"][0]["per_seed"][0]["unavailable"] = 0
    paths[0].write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="verifier counts do not sum to proposals"):
        aggregate(paths, bootstrap_replicates=1000)


def test_aggregator_rejects_protocol_mismatch(tmp_path):
    paths = _write_all(tmp_path)
    data = json.loads(paths[0].read_text(encoding="utf-8"))
    data["protocol"]["alpha_predeclared"] = 0.01
    paths[0].write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="protocol mismatch"):
        aggregate(paths, bootstrap_replicates=1000)


def test_aggregator_rejects_wrong_feature_width_for_wide_null_shard(tmp_path):
    paths = _write_all(tmp_path)
    wide_path = next(path for path in paths if "-wide_null_selection.json" in path.name)
    data = json.loads(wide_path.read_text(encoding="utf-8"))
    data["protocol"]["feature_count_by_family"]["wide_null_selection"] = 12
    wide_path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="feature-count protocol mismatch"):
        aggregate(paths, bootstrap_replicates=1000)



def test_aggregator_suppresses_tested_rate_ci_when_too_many_seed_bootstraps_are_undefined(tmp_path):
    paths = _write_all(tmp_path)
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        row = data["results"][0]["per_seed"][0]
        row.update({
            "proposed": 0,
            "abstained": 20,
            "tested": 0,
            "unavailable": 0,
            "accepted": 0,
            "train_reuse_tested": 0,
            "train_reuse_accepted": 0,
        })
        path.write_text(json.dumps(data), encoding="utf-8")

    target = next(path for path in paths if path.name == f"{EXPECTED_SEEDS[0]}-{FAMILIES[1]}.json")
    data = json.loads(target.read_text(encoding="utf-8"))
    row = data["results"][0]["per_seed"][0]
    row.update({
        "proposed": 10,
        "abstained": 10,
        "tested": 10,
        "unavailable": 0,
        "accepted": 1,
    })
    target.write_text(json.dumps(data), encoding="utf-8")

    result = aggregate(paths, bootstrap_replicates=2000)
    family = result["family_results"][FAMILIES[1]]
    assert family["seeds_with_tested_proposals"] == 1
    assert family["seed_cluster_bootstrap_valid_fraction_among_tested"] < 0.95
    assert family["seed_cluster_bootstrap_95_ci"] is None
    assert len(family["seed_cluster_bootstrap_95_ci_among_requested"]) == 2


def test_aggregator_rejects_boolean_seed_even_though_bool_is_an_int_subclass(tmp_path):
    paths = _write_all(tmp_path)
    data = json.loads(paths[0].read_text(encoding="utf-8"))
    data["protocol"]["seeds"] = [True]
    data["results"][0]["per_seed"][0]["seed"] = True
    paths[0].write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ValueError, match="exactly one seed"):
        aggregate(paths, bootstrap_replicates=1000)
