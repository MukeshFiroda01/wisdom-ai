from pathlib import Path
import json

import pytest

from research.nra_event.aggregate_g1_global_abstention_shards import (
    FAMILIES,
    aggregate_shards,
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
            "abstention_reasons": {"strict": {}, "permissive_global": {}},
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


def test_rejects_missing_or_duplicate_seed_shards(tmp_path):
    _shard(tmp_path / "a.json", 1)
    with pytest.raises(ValueError, match="coverage mismatch"):
        aggregate_shards([tmp_path / "a.json"], [1, 2], bootstrap_replicates=1000)
    _shard(tmp_path / "b.json", 1)
    with pytest.raises(ValueError, match="duplicate seed"):
        aggregate_shards([tmp_path / "a.json", tmp_path / "b.json"], [1, 2], bootstrap_replicates=1000)
