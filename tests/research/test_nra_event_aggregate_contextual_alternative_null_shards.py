"""Tests for strict family/seed aggregation of G1 alternative-null shards."""
import json

import pytest

from research.nra_event.aggregate_contextual_alternative_null_shards import (
    EXPECTED_SEEDS,
    FAMILIES,
    aggregate,
)


def _artifact(seed, family, accepted=1):
    row = {
        "seed": seed,
        "proposed": 10,
        "abstained": 10,
        "tested": 10,
        "unavailable": 0,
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


def test_aggregator_requires_all_210_shards_and_reports_seed_bootstrap(tmp_path):
    result = aggregate(_write_all(tmp_path), bootstrap_replicates=1000)
    assert result["shard_count"] == 210
    assert result["combined_nulls"]["tasks_requested"] == 3600
    assert result["combined_nulls"]["independent_verifier_accepts"] == 180
    assert len(result["combined_nulls"]["seed_cluster_bootstrap_95_ci"]) == 2
    assert result["true_switch"]["tasks_requested"] == 600


def test_aggregator_rejects_missing_shards(tmp_path):
    paths = _write_all(tmp_path)
    with pytest.raises(ValueError, match="coverage mismatch"):
        aggregate(paths[:-1], bootstrap_replicates=1000)


def test_aggregator_rejects_duplicate_shards(tmp_path):
    paths = _write_all(tmp_path)
    with pytest.raises(ValueError, match="duplicate shard"):
        aggregate(paths + [paths[0]], bootstrap_replicates=1000)


def test_aggregator_rejects_protocol_mismatch(tmp_path):
    paths = _write_all(tmp_path)
    data = json.loads(paths[0].read_text(encoding="utf-8"))
    data["protocol"]["alpha_predeclared"] = 0.01
    paths[0].write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="protocol mismatch"):
        aggregate(paths, bootstrap_replicates=1000)


def test_aggregator_marks_zero_tested_seed_undefined_but_keeps_pooled_rate(tmp_path):
    paths = _write_all(tmp_path)
    target = tmp_path / f"{EXPECTED_SEEDS[0]}-homoskedastic_correlated.json"
    data = json.loads(target.read_text(encoding="utf-8"))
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
    target.write_text(json.dumps(data), encoding="utf-8")
    result = aggregate(paths, bootstrap_replicates=1000)
    family = result["family_results"]["homoskedastic_correlated"]
    assert family["per_seed"][0]["false_acceptance_among_tested"] is None
    assert family["seed_rate_defined_count"] == 29
    assert family["seed_rate_undefined_count"] == 1
    assert family["p_values_tested"] == 290
    assert family["independent_verifier_accepts"] == 29
    assert family["false_acceptance_among_tested_pooled"] == pytest.approx(0.1)
    assert len(family["seed_cluster_bootstrap_95_ci"]) == 2
    assert family["seed_cluster_bootstrap_valid_replicates"] >= 950
