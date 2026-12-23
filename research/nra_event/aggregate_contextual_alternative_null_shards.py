"""Strict aggregation of the 210 G1 alternative-null family/seed artifacts.

The bootstrap unit is the seed. Tasks within a seed are never treated as
independent observations. Missing, duplicate, or protocol-mismatched shards
cause a hard failure instead of a partial aggregate.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

EXPECTED_SEEDS = (20261231, *range(20270101, 20270130))
FAMILIES = (
    "true_switch",
    "homoskedastic_correlated",
    "heteroskedastic_independent",
    "heteroskedastic_correlated",
    "smooth_nonlinear",
    "heavy_tail_contamination",
    "high_dimensional_selection",
)
COUNT_FIELDS = (
    "proposed",
    "abstained",
    "tested",
    "unavailable",
    "accepted",
    "train_reuse_tested",
    "train_reuse_accepted",
)
EXPECTED_PROTOCOL = {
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
}


def _load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    protocol = data.get("protocol")
    if not isinstance(protocol, dict):
        raise ValueError(f"{path}: missing protocol")
    for key, expected in EXPECTED_PROTOCOL.items():
        if protocol.get(key) != expected:
            raise ValueError(f"{path}: protocol mismatch for {key}")
    seeds = protocol.get("seeds")
    families = protocol.get("families")
    if not isinstance(seeds, list) or len(seeds) != 1 or not isinstance(seeds[0], int):
        raise ValueError(f"{path}: expected exactly one seed")
    if not isinstance(families, list) or len(families) != 1 or families[0] not in FAMILIES:
        raise ValueError(f"{path}: expected exactly one predeclared family")
    results = data.get("results")
    if not isinstance(results, list) or len(results) != 1:
        raise ValueError(f"{path}: expected exactly one family result")
    result = results[0]
    if result.get("family") != families[0] or result.get("tasks_requested") != 20:
        raise ValueError(f"{path}: family/task count mismatch")
    per_seed = result.get("per_seed")
    if not isinstance(per_seed, list) or len(per_seed) != 1 or per_seed[0].get("seed") != seeds[0]:
        raise ValueError(f"{path}: per-seed row mismatch")
    row = per_seed[0]
    for field in COUNT_FIELDS:
        value = row.get(field)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{path}: invalid count {field}")
    if row["proposed"] + row["abstained"] != 20:
        raise ValueError(f"{path}: proposal/abstention counts do not sum to 20")
    if row["tested"] + row["unavailable"] != row["proposed"]:
        raise ValueError(f"{path}: verifier counts do not sum to proposals")
    if row["accepted"] > row["tested"] or row["train_reuse_accepted"] > row["train_reuse_tested"]:
        raise ValueError(f"{path}: accepted count exceeds tested count")
    return {"seed": seeds[0], "family": families[0], "counts": row}


def _bootstrap_ratio(accepted: list[int], tested: list[int], replicates: int, seed: int) -> tuple[list[float], int]:
    """Seed-cluster bootstrap for a pooled rate; zero-tested seeds remain valid clusters."""
    if len(accepted) != len(EXPECTED_SEEDS) or len(tested) != len(EXPECTED_SEEDS) or replicates < 1000:
        raise ValueError("expected 30 seed count pairs and at least 1000 bootstrap replicates")
    rng = np.random.default_rng(seed)
    numerators = np.asarray(accepted, dtype=np.int64)
    denominators = np.asarray(tested, dtype=np.int64)
    indices = rng.integers(0, numerators.size, size=(replicates, numerators.size))
    sampled_numerators = numerators[indices].sum(axis=1)
    sampled_denominators = denominators[indices].sum(axis=1)
    valid = sampled_denominators > 0
    if int(valid.sum()) < int(0.95 * replicates):
        raise ValueError("too many bootstrap resamples have no independently tested proposals")
    rates = sampled_numerators[valid] / sampled_denominators[valid]
    low, high = np.quantile(rates, [0.025, 0.975])
    return [float(low), float(high)], int(valid.sum())


def aggregate(paths: list[Path], bootstrap_replicates: int = 20000) -> dict:
    rows = [_load(path) for path in paths]
    keyed = {}
    for row in rows:
        key = (row["seed"], row["family"])
        if key in keyed:
            raise ValueError(f"duplicate shard: {key}")
        keyed[key] = row["counts"]

    expected = {(seed, family) for seed in EXPECTED_SEEDS for family in FAMILIES}
    actual = set(keyed)
    if actual != expected:
        raise ValueError(
            f"shard coverage mismatch: missing={len(expected-actual)}, "
            f"unexpected={len(actual-expected)}"
        )

    def summarize(families: tuple[str, ...]) -> dict:
        per_seed = []
        totals = {field: 0 for field in COUNT_FIELDS}
        for seed in EXPECTED_SEEDS:
            selected = [keyed[(seed, family)] for family in families]
            for field in COUNT_FIELDS:
                totals[field] += sum(row[field] for row in selected)
            denominator = sum(row["tested"] for row in selected)
            per_seed.append({
                "seed": seed,
                "tasks_requested": 20 * len(families),
                "proposed": sum(row["proposed"] for row in selected),
                "abstained": sum(row["abstained"] for row in selected),
                "tested": denominator,
                "accepted": sum(row["accepted"] for row in selected),
                "false_acceptance_among_tested": (
                    sum(row["accepted"] for row in selected) / denominator
                    if denominator else None
                ),
                "false_acceptance_among_requested": (
                    sum(row["accepted"] for row in selected) / (20 * len(families))
                ),
                "invalid_train_reuse_rate": (
                    sum(row["train_reuse_accepted"] for row in selected)
                    / sum(row["train_reuse_tested"] for row in selected)
                    if sum(row["train_reuse_tested"] for row in selected) else None
                ),
            })
        rates = [row["false_acceptance_among_tested"] for row in per_seed]
        defined_rates = [rate for rate in rates if rate is not None]
        accepted_by_seed = [row["accepted"] for row in per_seed]
        tested_by_seed = [row["tested"] for row in per_seed]
        pooled_tested = totals["tested"]
        pooled_accepted = totals["accepted"]
        if pooled_tested == 0:
            raise ValueError("no independently tested null proposals across all seeds; false-acceptance rate is not estimable")
        requested = len(EXPECTED_SEEDS) * 20 * len(families)
        bootstrap_ci, valid_bootstrap_replicates = _bootstrap_ratio(
            accepted_by_seed, tested_by_seed, bootstrap_replicates,
            20261222 + sum(map(ord, "+".join(families))),
        )
        return {
            "families": list(families),
            "tasks_requested": requested,
            "candidate_proposed": totals["proposed"],
            "discovery_abstained": totals["abstained"],
            "p_values_tested": pooled_tested,
            "p_values_unavailable": totals["unavailable"],
            "independent_verifier_accepts": pooled_accepted,
            "false_acceptance_among_tested_pooled": pooled_accepted / pooled_tested,
            "false_acceptance_among_requested_pooled": pooled_accepted / requested,
            "mean_seed_false_acceptance_among_tested": float(np.mean(defined_rates)) if defined_rates else None,
            "seed_rate_defined_count": len(defined_rates),
            "seed_rate_undefined_count": len(rates) - len(defined_rates),
            "seed_cluster_bootstrap_95_ci": bootstrap_ci,
            "seed_cluster_bootstrap_valid_replicates": valid_bootstrap_replicates,
            "seed_cluster_bootstrap_total_replicates": bootstrap_replicates,
            "per_seed": per_seed,
            "invalid_train_reuse_accepts": totals["train_reuse_accepted"],
            "invalid_train_reuse_tested": totals["train_reuse_tested"],
            "invalid_train_reuse_rate": (
                totals["train_reuse_accepted"] / totals["train_reuse_tested"]
                if totals["train_reuse_tested"] else None
            ),
        }

    family_results = {}
    for index, family in enumerate(FAMILIES):
        family_results[family] = summarize((family,))
    null_families = tuple(f for f in FAMILIES if f != "true_switch")
    return {
        "seed_count": len(EXPECTED_SEEDS),
        "shard_count": len(rows),
        "expected_shard_count": len(EXPECTED_SEEDS) * len(FAMILIES),
        "seeds": list(EXPECTED_SEEDS),
        "bootstrap_replicates": bootstrap_replicates,
        "bootstrap_unit": "seed; tasks within seed remain clustered",
        "family_results": family_results,
        "combined_nulls": summarize(null_families),
        "true_switch": family_results["true_switch"],
        "interpretation": (
            "These synthetic alternative-null mechanisms are separate stress "
            "families. Report each family and the combined nulls; do not treat "
            "the combined mixture as a universal FDR estimate. The leaked "
            "training-reuse comparator is invalid and diagnostic only."
        ),
    }


def main() -> None:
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
        "combined_null_false_acceptance": result["combined_nulls"]["false_acceptance_among_tested_pooled"],
        "combined_null_seed_bootstrap_95_ci": result["combined_nulls"]["seed_cluster_bootstrap_95_ci"],
    }, indent=2))


if __name__ == "__main__":
    main()
