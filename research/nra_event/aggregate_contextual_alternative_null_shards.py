"""Strict aggregation of the 240 G1 alternative-null family/seed artifacts.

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
    "wide_null_selection",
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
    if not isinstance(seeds, list) or len(seeds) != 1 or type(seeds[0]) is not int:
        raise ValueError(f"{path}: expected exactly one seed")
    if not isinstance(families, list) or len(families) != 1 or families[0] not in FAMILIES:
        raise ValueError(f"{path}: expected exactly one predeclared family")
    feature_counts = protocol.get("feature_count_by_family")
    expected_features = 64 if families[0] == "wide_null_selection" else 12
    if not isinstance(feature_counts, dict) or feature_counts.get(families[0]) != expected_features:
        raise ValueError(f"{path}: feature-count protocol mismatch for {families[0]}")
    results = data.get("results")
    if not isinstance(results, list) or len(results) != 1:
        raise ValueError(f"{path}: expected exactly one family result")
    result = results[0]
    if not isinstance(result, dict):
        raise ValueError(f"{path}: family result must be an object")
    if result.get("family") != families[0] or result.get("tasks_requested") != 20:
        raise ValueError(f"{path}: family/task count mismatch")
    per_seed = result.get("per_seed")
    if not isinstance(per_seed, list) or len(per_seed) != 1 or not isinstance(per_seed[0], dict) or per_seed[0].get("seed") != seeds[0]:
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
    if row["tested"] > row["proposed"] or row["accepted"] > row["tested"]:
        raise ValueError(f"{path}: verifier counts exceed proposal/test denominators")
    if row["train_reuse_tested"] > row["proposed"] or row["train_reuse_accepted"] > row["train_reuse_tested"]:
        raise ValueError(f"{path}: train-reuse diagnostic counts exceed proposal/test denominators")
    return {"seed": seeds[0], "family": families[0], "counts": row}


def _cluster_ratio_interval(
    numerators: list[int],
    denominators: list[int],
    replicates: int,
    seed: int,
) -> dict:
    """Bootstrap a pooled rate by resampling independent seeds, never tasks."""
    if (
        len(numerators) != len(EXPECTED_SEEDS)
        or len(denominators) != len(EXPECTED_SEEDS)
        or replicates < 1000
        or any(type(value) is not int or value < 0 for value in numerators + denominators)
        or any(numerator > denominator for numerator, denominator in zip(numerators, denominators))
    ):
        raise ValueError("expected 30 valid seed count pairs and at least 1000 bootstrap replicates")
    numerator = np.asarray(numerators, dtype=np.float64)
    denominator = np.asarray(denominators, dtype=np.float64)
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, numerator.size, size=(replicates, numerator.size))
    numerator_draws = numerator[indices].sum(axis=1)
    denominator_draws = denominator[indices].sum(axis=1)
    valid = denominator_draws > 0
    fraction = float(valid.mean())
    interval = None
    if fraction >= 0.95:
        low, high = np.quantile(
            numerator_draws[valid] / denominator_draws[valid], [0.025, 0.975]
        )
        interval = [float(low), float(high)]
    total_denominator = int(sum(denominators))
    total_numerator = int(sum(numerators))
    return {
        "pooled_rate": total_numerator / total_denominator if total_denominator else None,
        "seed_cluster_95_ci": interval,
        "valid_bootstrap_fraction": fraction,
    }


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
                "verifier_acceptance_rate_among_tested": (
                    sum(row["accepted"] for row in selected) / denominator
                    if denominator else None
                ),
                "verifier_acceptance_rate_among_requested": (
                    sum(row["accepted"] for row in selected) / (20 * len(families))
                ),
                "invalid_train_reuse_rate": (
                    sum(row["train_reuse_accepted"] for row in selected)
                    / sum(row["train_reuse_tested"] for row in selected)
                    if sum(row["train_reuse_tested"] for row in selected) else None
                ),
            })
        pooled_tested = totals["tested"]
        pooled_accepted = totals["accepted"]
        requested = len(EXPECTED_SEEDS) * 20 * len(families)
        accepted_by_seed = [row["accepted"] for row in per_seed]
        requested_by_seed = [row["tasks_requested"] for row in per_seed]
        proposed_by_seed = [row["proposed"] for row in per_seed]
        tested_by_seed = [row["tested"] for row in per_seed]
        seed_tag = 20261222 + sum(map(ord, "+".join(families)))
        requested_interval = _cluster_ratio_interval(
            accepted_by_seed, requested_by_seed, bootstrap_replicates, seed_tag
        )
        proposed_interval = _cluster_ratio_interval(
            accepted_by_seed, proposed_by_seed, bootstrap_replicates, seed_tag + 1
        )
        tested_interval = _cluster_ratio_interval(
            accepted_by_seed, tested_by_seed, bootstrap_replicates, seed_tag + 2
        )
        tested_seed_rates = [
            row["verifier_acceptance_rate_among_tested"]
            for row in per_seed
            if row["verifier_acceptance_rate_among_tested"] is not None
        ]
        return {
            "families": list(families),
            "tasks_requested": requested,
            "candidate_proposed": totals["proposed"],
            "discovery_abstained": totals["abstained"],
            "p_values_tested": pooled_tested,
            "p_values_unavailable": totals["unavailable"],
            "independent_verifier_accepts": pooled_accepted,
            "verifier_acceptance_rate_among_tested_pooled": tested_interval["pooled_rate"],
            "verifier_acceptance_rate_among_proposed_pooled": proposed_interval["pooled_rate"],
            "verifier_acceptance_rate_among_requested_pooled": requested_interval["pooled_rate"],
            "mean_seed_verifier_acceptance_rate_among_tested": (
                float(np.mean(tested_seed_rates)) if tested_seed_rates else None
            ),
            "seed_cluster_bootstrap_95_ci": tested_interval["seed_cluster_95_ci"],
            "seed_cluster_bootstrap_valid_fraction_among_tested": tested_interval["valid_bootstrap_fraction"],
            "seed_cluster_bootstrap_95_ci_among_proposed": proposed_interval["seed_cluster_95_ci"],
            "seed_cluster_bootstrap_valid_fraction_among_proposed": proposed_interval["valid_bootstrap_fraction"],
            "seed_cluster_bootstrap_95_ci_among_requested": requested_interval["seed_cluster_95_ci"],
            "seed_cluster_bootstrap_valid_fraction_among_requested": requested_interval["valid_bootstrap_fraction"],
            "seeds_with_tested_proposals": len(tested_seed_rates),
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
        "combined_null_false_acceptance": result["combined_nulls"]["verifier_acceptance_rate_among_tested_pooled"],
        "combined_null_seed_bootstrap_95_ci": result["combined_nulls"]["seed_cluster_bootstrap_95_ci"],
    }, indent=2))


if __name__ == "__main__":
    main()
