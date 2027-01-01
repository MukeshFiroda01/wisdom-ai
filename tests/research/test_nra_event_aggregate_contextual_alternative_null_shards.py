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
        "candidate_p_values": [
            {"task_index": index, "p_value": 0.01 if index < accepted else 0.5}
            for index in range(10)
        ],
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
            "multiplicity_method": "by",
            "multiplicity_q_predeclared": 0.01,
            "multiplicity_family": "all finite candidate p-values across all seven generator families and all 30 seeds",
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
    assert result["combined_nulls"]["tasks_requested"] == 3000
    assert result["combined_nulls"]["independent_verifier_accepts"] == 150
    assert result["combined_non_switch"]["tasks_requested"] == 3600
    assert result["multiple_testing_diagnostic"]["method"] == "Benjamini-Yekutieli"
    assert result["multiple_testing_diagnostic"]["q_predeclared"] == 0.01
    assert result["multiple_testing_diagnostic"]["raw_p_values_included"] == 2100
    assert result["multiple_testing_diagnostic"]["adjusted_rejections_total"] == 0
    calibration = result["multiple_testing_diagnostic"]["combined_strict_null_p_value_calibration"]
    assert calibration["families"] == [
        "homoskedastic_correlated",
        "heteroskedastic_independent",
        "heteroskedastic_correlated",
        "heavy_tail_contamination",
        "high_dimensional_selection",
    ]
    assert len(calibration["thresholds"]) == 6
    assert all(row["tests"] == 1500 for row in calibration["thresholds"])
    assert all(row["seed_cluster_bootstrap95_ratio_of_totals"] is not None
               for row in calibration["thresholds"])

    assert len(result["combined_nulls"]["seed_cluster_bootstrap_95_ci"]) == 2
    assert result["combined_nulls"]["mean_seed_verifier_acceptance_rate_among_requested"] == pytest.approx(0.05)
    assert len(result["combined_nulls"]["seed_cluster_bootstrap_95_ci_among_requested"]) == 2
    assert result["combined_nulls"]["mean_seed_independent_test_coverage"] == pytest.approx(0.5)
    assert len(result["combined_nulls"]["seed_cluster_bootstrap_95_ci_test_coverage"]) == 2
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


def test_aggregator_reports_false_acceptance_rate_among_proposals_and_keeps_zero_proposal_seed(tmp_path):
    paths = _write_all(tmp_path)
    zero_seed = EXPECTED_SEEDS[0]
    for path in paths:
        if not path.name.startswith(f"{zero_seed}-"):
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        row = data["results"][0]["per_seed"][0]
        row.update({
            "proposed": 0,
            "abstained": 20,
            "tested": 0,
            "unavailable": 0,
            "accepted": 0,
            "candidate_p_values": [],
            "train_reuse_tested": 0,
            "train_reuse_accepted": 0,
        })
        path.write_text(json.dumps(data), encoding="utf-8")

    result = aggregate(paths, bootstrap_replicates=1000)
    nulls = result["combined_nulls"]
    assert nulls["false_acceptance_rate_among_proposed_pooled"] == pytest.approx(0.10)
    assert len(nulls["false_acceptance_rate_among_proposed_wilson95_descriptive"]) == 2
    assert len(nulls["false_acceptance_rate_among_proposed_95_ci"]) == 2
    assert not any("fdr" in key.lower() for key in nulls)
    assert nulls["seed_count_with_proposed_candidates"] == 29
    assert nulls["seed_count_with_tested_proposals"] == 29
    zero_seed_row = next(row for row in nulls["per_seed"] if row["seed"] == zero_seed)
    assert zero_seed_row["verifier_acceptance_rate_among_proposed"] is None
    assert zero_seed_row["verifier_acceptance_rate_among_tested"] is None


def test_true_switch_family_is_not_included_in_null_false_acceptance_summary(tmp_path):
    result = aggregate(_write_all(tmp_path), bootstrap_replicates=1000)
    true_switch = result["family_results"]["true_switch"]
    combined_nulls = result["combined_nulls"]
    assert "false_acceptance_rate_among_proposed_pooled" not in true_switch
    assert "verifier_acceptance_rate_among_proposed_pooled" in true_switch
    assert result["family_results"]["smooth_nonlinear"]["families"] == ["smooth_nonlinear"]
    assert result["multiple_testing_diagnostic"]["adjusted_rejections_by_generator_family"]["smooth_nonlinear"] == 0
    assert combined_nulls["tasks_requested"] == 3000
    assert combined_nulls["false_acceptance_rate_among_proposed_pooled"] == pytest.approx(0.1)
    assert len(combined_nulls["false_acceptance_rate_among_proposed_95_ci"]) == 2


def test_aggregator_applies_by_to_complete_predeclared_candidate_family(tmp_path):
    paths = _write_all(tmp_path)
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        row = data["results"][0]["per_seed"][0]
        row["accepted"] = 10
        row["candidate_p_values"] = [
            {"task_index": index, "p_value": 1.0e-10}
            for index in range(10)
        ]
        path.write_text(json.dumps(data), encoding="utf-8")

    result = aggregate(paths, bootstrap_replicates=1000)
    diagnostic = result["multiple_testing_diagnostic"]
    assert diagnostic["raw_p_values_included"] == 2100
    assert diagnostic["adjusted_rejections_total"] == 2100
    assert diagnostic["adjusted_rejections_in_strict_null_families"] == 1500
    assert all(count == 300 for count in diagnostic["adjusted_rejections_by_generator_family"].values())


def test_aggregator_rejects_missing_candidate_p_value_records(tmp_path):
    paths = _write_all(tmp_path)
    data = json.loads(paths[0].read_text(encoding="utf-8"))
    data["results"][0]["per_seed"][0]["candidate_p_values"].pop()
    paths[0].write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="candidate p-value records"):
        aggregate(paths, bootstrap_replicates=1000)


def test_aggregator_rejects_raw_acceptance_count_inconsistent_with_p_values(tmp_path):
    paths = _write_all(tmp_path)
    data = json.loads(paths[0].read_text(encoding="utf-8"))
    data["results"][0]["per_seed"][0]["accepted"] = 0
    paths[0].write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="accepted count disagrees"):
        aggregate(paths, bootstrap_replicates=1000)


def test_p_value_calibration_diagnostic_preserves_zero_test_seed_clusters():
    from research.nra_event.aggregate_contextual_alternative_null_shards import (
        _p_value_calibration,
    )

    family = "homoskedastic_correlated"
    records = [
        {"seed": seed, "task_index": index, "p_value": 0.5}
        for seed in EXPECTED_SEEDS[1:]
        for index in range(2)
    ]
    result = _p_value_calibration(
        {family: records}, (family,), bootstrap_replicates=1000
    )
    assert all(row["seed_count_with_tested_p_values"] == 29
               for row in result["thresholds"])
    assert all(row["bootstrap_valid_fraction"] == 1.0
               for row in result["thresholds"])
    assert all(row["tests"] == 58 for row in result["thresholds"])
