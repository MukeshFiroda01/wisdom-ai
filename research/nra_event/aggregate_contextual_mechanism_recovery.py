"""Strict seed-level aggregation for the 30 G1 exact mechanism-recovery shards."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

SEEDS = (20261231, *range(20270101, 20270130))
FIELDS = (
    "candidate_present", "context_feature_exact", "threshold_within_absolute_tolerance",
    "lower_support_exact", "upper_support_exact",
    "lower_coefficients_within_tolerance", "upper_coefficients_within_tolerance",
    "exact_mechanism_recovered",
)
PROTOCOL = {
    "tasks_requested": 20,
    "train_size": 500,
    "noise_scale": 0.04,
    "max_features": 2,
    "minimum_improvement_bic": 6.0,
    "expected_context_feature": 0,
    "expected_threshold": 0.0,
    "expected_lower_support": [1, 3],
    "expected_upper_support": [2, 4],
    "expected_lower_coefficients": [1.2, 2.0, -0.5],
    "expected_upper_coefficients": [-0.7, -1.5, 0.8],
    "threshold_absolute_tolerance": 0.10,
    "coefficient_absolute_tolerance": 0.15,
    "exact_recovery_requires_all_components": True,
    "acceptance_floor_unchanged": 0.99,
}


def _load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    protocol = data.get("protocol")
    if not isinstance(protocol, dict):
        raise ValueError(f"{path}: missing protocol")
    seed = protocol.get("seed")
    if seed not in SEEDS:
        raise ValueError(f"{path}: unexpected seed")
    for key, value in PROTOCOL.items():
        if protocol.get(key) != value:
            raise ValueError(f"{path}: protocol mismatch for {key}")
    counts = data.get("counts")
    if not isinstance(counts, dict):
        raise ValueError(f"{path}: missing counts")
    for field in FIELDS:
        value = counts.get(field)
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 20:
            raise ValueError(f"{path}: invalid count for {field}")
    reasons = data.get("abstention_reasons")
    if not isinstance(reasons, dict) or any(
        isinstance(value, bool) or not isinstance(value, int) or value < 0
        for value in reasons.values()
    ):
        raise ValueError(f"{path}: invalid abstention reasons")
    if counts["candidate_present"] + sum(reasons.values()) != 20:
        raise ValueError(f"{path}: candidate/abstention count mismatch")
    for field in FIELDS[1:]:
        if counts[field] > counts["candidate_present"]:
            raise ValueError(f"{path}: component count exceeds candidate count: {field}")
    if counts["exact_mechanism_recovered"] > min(counts[field] for field in FIELDS[1:]):
        raise ValueError(f"{path}: exact recovery exceeds a component count")
    return {"seed": seed, "counts": counts}


def aggregate(paths: list[Path], replicates: int = 20000) -> dict:
    if replicates < 1000:
        raise ValueError("at least 1000 seed-bootstrap replicates required")
    rows = [_load(path) for path in paths]
    keyed = {}
    for row in rows:
        if row["seed"] in keyed:
            raise ValueError(f"duplicate seed: {row['seed']}")
        keyed[row["seed"]] = row["counts"]
    if set(keyed) != set(SEEDS):
        raise ValueError(
            f"seed coverage mismatch: missing={len(set(SEEDS)-set(keyed))}, "
            f"unexpected={len(set(keyed)-set(SEEDS))}"
        )
    total_tasks = len(SEEDS) * 20
    totals = {field: sum(keyed[s][field] for s in SEEDS) for field in FIELDS}
    per_seed = [
        {"seed": seed, **keyed[seed],
         "exact_recovery_rate": keyed[seed]["exact_mechanism_recovered"] / 20}
        for seed in SEEDS
    ]
    rates = np.asarray([row["exact_recovery_rate"] for row in per_seed], dtype=np.float64)
    rng = np.random.default_rng(20261223)
    draws = rng.integers(0, len(SEEDS), size=(replicates, len(SEEDS)))
    boot = rates[draws].mean(axis=1)
    low, high = np.quantile(boot, [0.025, 0.975])
    return {
        "seed_count": len(SEEDS),
        "shard_count": len(rows),
        "tasks_requested": total_tasks,
        "bootstrap_replicates": replicates,
        "bootstrap_unit": "seed",
        "counts": totals,
        "rates_among_all_requested": {field: totals[field] / total_tasks for field in FIELDS},
        "exact_recovery_seed_cluster_bootstrap_95_ci": [float(low), float(high)],
        "acceptance_floor": 0.99,
        "gate_floor_met_by_point_estimate": totals["exact_mechanism_recovered"] / total_tasks >= 0.99,
        "gate_floor_met_by_lower_confidence_bound": float(low) >= 0.99,
        "per_seed": per_seed,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("artifacts", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap-replicates", type=int, default=20000)
    args = parser.parse_args()
    result = aggregate(args.artifacts, args.bootstrap_replicates)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "shards": result["shard_count"],
        "exact_recovery_rate": result["rates_among_all_requested"]["exact_mechanism_recovered"],
        "seed_cluster_bootstrap_95_ci": result["exact_recovery_seed_cluster_bootstrap_95_ci"],
    }, indent=2))
