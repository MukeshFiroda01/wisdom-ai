from pathlib import Path
import json

import pytest
import numpy as np

from research.nra_event.aggregate_g1_global_abstention_shards import (
    FAMILIES,
    aggregate_shards,
    _bootstrap_ratio,
)


def _shard(path: Path, seed: int, multiplier: int = 1):
    rows = []
    for family in FAMILIES:
        strict = {
            "proposed": 4 * multiplier,
            "abstained": 1 * multiplier,
            "verifier_tested": 4 * multiplier,
            "verifier_accepted": 0 if family != "true_switch" else 4 * multiplier,
            "exact_recovery": 4 * multiplier if family == "true_switch" else 0,
        }
        permissive = {
            "proposed": 5 * multiplier,
            "abstained": 0,
            "verifier_tested": 5 * multiplier,
            "verifier_accepted": 0 if family != "true_switch" else 5 * multiplier,
            "exact_recovery": 5 * multiplier if family == "true_switch" else 0,
        }
        rows.append({
            "family": family,
            "seed": seed,
            "counts": {"strict": strict, "permissive_global": permissive},
            "abstention_reasons": {
                "strict": {"ambiguous": 1 * multiplier},
                "permissive_global": {},
            },
        })
    payload = {
        "protocol": {"seeds": [seed], "tasks_per_family_per_seed": 5},
        "per_seed": rows,
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_aggregates_complete_seed_shards_and_preserves_paired_counts(tmp_path):
    _shard(tmp_path / "g1-global-abstention-seed-1.json", 1)
    _shard(tmp_path / "g1-global-abstention-seed-2.json", 2)
    result = aggregate_shards(
        list(tmp_path.glob("*.json")), [1, 2], bootstrap_replicates=1000
    )
    true = result["family_results"][0]
    assert true["strict"]["exact_recovery"] == 8
    assert true["permissive_global"]["exact_recovery"] == 10
    assert true["paired_permissive_minus_strict"]["exact_recovery"]["mean_per_seed_difference"] == 1
    assert result["combined_nulls"]["strict"]["false_acceptance_rate_among_tested"] == 0
    assert result["combined_nulls"]["strict"]["false_acceptance_rate_among_all_null_tasks"] == 0
    assert result["combined_nulls"]["strict"]["verifier_coverage_rate"] == pytest.approx(0.8)


def test_rejects_missing_or_duplicate_seed_shards(tmp_path):
    _shard(tmp_path / "a.json", 1)
    with pytest.raises(ValueError, match="coverage mismatch"):
        aggregate_shards([tmp_path / "a.json"], [1, 2], bootstrap_replicates=1000)
    _shard(tmp_path / "b.json", 1)
    with pytest.raises(ValueError, match="duplicate seed"):
        aggregate_shards([tmp_path / "a.json", tmp_path / "b.json"], [1, 2], bootstrap_replicates=1000)



def test_reports_false_acceptance_both_among_tested_and_all_null_tasks(tmp_path):
    first = tmp_path / "g1-global-abstention-seed-1.json"
    second = tmp_path / "g1-global-abstention-seed-2.json"
    _shard(first, 1)
    _shard(second, 2)
    payload = json.loads(first.read_text(encoding="utf-8"))
    null_row = next(row for row in payload["per_seed"] if row["family"] != "true_switch")
    null_row["counts"]["strict"]["verifier_accepted"] = 1
    first.write_text(json.dumps(payload), encoding="utf-8")

    result = aggregate_shards([first, second], [1, 2], bootstrap_replicates=1000)
    strict = result["combined_nulls"]["strict"]
    assert strict["tasks_requested"] == 60
    assert strict["verifier_tested"] == 48
    assert strict["verifier_accepted"] == 1
    assert strict["false_acceptance_rate_among_tested"] == pytest.approx(1 / 48)
    assert strict["false_acceptance_rate_among_all_null_tasks"] == pytest.approx(1 / 60)
    assert strict["false_acceptance_among_all_null_tasks_seed_cluster_ci"]
    assert strict["per_seed"][0]["false_acceptance_rate_among_all_null_tasks"] == pytest.approx(1 / 30)



def test_aggregator_family_schema_matches_actual_null_generator():
    from research.nra_event.benchmark_contextual_alternative_nulls import FAMILIES as GENERATOR_FAMILIES
    assert FAMILIES == tuple(
        family for family in GENERATOR_FAMILIES
        if family != "wide_null_selection"
    )
    assert "heavy_tail_contamination" in FAMILIES
    assert "high_dimensional_selection" in FAMILIES
    assert "wide_null_selection" in GENERATOR_FAMILIES
    assert "wide_null_selection" not in FAMILIES



def test_rejects_protocol_drift_between_seed_shards(tmp_path):
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    _shard(first, 1)
    _shard(second, 2)
    payload = json.loads(second.read_text(encoding="utf-8"))
    payload["protocol"]["tasks_per_family_per_seed"] = 6
    second.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="protocol differs"):
        aggregate_shards([first, second], [1, 2], bootstrap_replicates=1000)


def test_rejects_impossible_counts_before_aggregation(tmp_path):
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    _shard(first, 1)
    _shard(second, 2)
    payload = json.loads(first.read_text(encoding="utf-8"))
    payload["per_seed"][0]["counts"]["strict"]["verifier_accepted"] = 5
    first.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="counts violate"):
        aggregate_shards([first, second], [1, 2], bootstrap_replicates=1000)



def test_bootstrap_ratio_reports_undefined_interval_when_all_verifier_denominators_are_zero():
    result = _bootstrap_ratio(
        np.asarray([0, 0], dtype=float),
        np.asarray([0, 0], dtype=float),
        replicates=1000,
        rng=np.random.default_rng(17),
    )
    assert result["seed_cluster_bootstrap_95_ci"] is None
    assert result["valid_replicates"] == 0
    assert result["interval_defined"] is False
    assert result["valid_denominator_fraction"] == 0.0


def test_bootstrap_ratio_reports_sparse_denominator_without_aborting_aggregation():
    result = _bootstrap_ratio(
        np.asarray([0, 0, 0, 1], dtype=float),
        np.asarray([0, 0, 0, 1], dtype=float),
        replicates=1000,
        rng=np.random.default_rng(18),
    )
    assert result["interval_defined"] is False
    assert result["seed_cluster_bootstrap_95_ci"] is None
    assert result["valid_denominator_fraction"] < 0.95


def test_bootstrap_ratio_rejects_impossible_counts():
    with pytest.raises(ValueError, match="numerator <= denominator"):
        _bootstrap_ratio(
            np.asarray([2, 0], dtype=float),
            np.asarray([1, 1], dtype=float),
            replicates=1000,
            rng=np.random.default_rng(19),
        )



def test_rejects_duplicate_json_keys_in_seed_shards(tmp_path):
    shard = tmp_path / "duplicate.json"
    shard.write_text(
        '{"protocol": {"seeds": [1], "seeds": [2]}, "per_seed": []}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicate JSON object key"):
        aggregate_shards([shard], [1, 2], bootstrap_replicates=1000)


def test_rejects_non_object_shard_root(tmp_path):
    shard = tmp_path / "not-an-object.json"
    shard.write_text('[]', encoding="utf-8")
    with pytest.raises(ValueError, match="shard root must be an object"):
        aggregate_shards([shard], [1, 2], bootstrap_replicates=1000)



def test_rejects_exact_recovery_claims_on_null_families(tmp_path):
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    _shard(first, 1)
    _shard(second, 2)
    payload = json.loads(first.read_text(encoding="utf-8"))
    null_row = next(row for row in payload["per_seed"] if row["family"] != "true_switch")
    null_row["counts"]["strict"]["exact_recovery"] = 1
    first.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="family bounds"):
        aggregate_shards([first, second], [1, 2], bootstrap_replicates=1000)
