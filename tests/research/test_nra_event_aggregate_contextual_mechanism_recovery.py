import json

import pytest

from research.nra_event.aggregate_contextual_mechanism_recovery import (
    FIELDS, PROTOCOL, SEEDS, aggregate,
)


def _write_shards(tmp_path):
    paths = []
    for seed in SEEDS:
        counts = {field: 20 for field in FIELDS}
        data = {
            "protocol": {"seed": seed, **PROTOCOL},
            "counts": counts,
            "rates_among_all_requested": {field: 1.0 for field in FIELDS},
            "abstention_reasons": {},
        }
        path = tmp_path / f"{seed}.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        paths.append(path)
    return paths


def test_aggregator_requires_all_30_seeds_and_bootstraps_by_seed(tmp_path):
    result = aggregate(_write_shards(tmp_path), replicates=1000)
    assert result["shard_count"] == 30
    assert result["tasks_requested"] == 600
    assert result["counts"]["exact_mechanism_recovered"] == 600
    assert result["gate_floor_met_by_lower_confidence_bound"]


def test_aggregator_rejects_missing_and_duplicate_seeds(tmp_path):
    paths = _write_shards(tmp_path)
    with pytest.raises(ValueError, match="coverage mismatch"):
        aggregate(paths[:-1], replicates=1000)
    with pytest.raises(ValueError, match="duplicate seed"):
        aggregate(paths + [paths[0]], replicates=1000)


def test_aggregator_rejects_protocol_mismatch(tmp_path):
    paths = _write_shards(tmp_path)
    data = json.loads(paths[0].read_text(encoding="utf-8"))
    data["protocol"]["coefficient_absolute_tolerance"] = 0.5
    paths[0].write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="protocol mismatch"):
        aggregate(paths, replicates=1000)
\n\ndef test_aggregator_protocol_matches_shard_coefficient_tolerance():\n    assert PROTOCOL["coefficient_absolute_tolerance"] == COEFFICIENT_ABS_TOLERANCE\n