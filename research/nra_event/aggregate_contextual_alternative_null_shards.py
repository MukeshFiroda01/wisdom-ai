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


def _bootstrap(values: list[float], replicates: int, seed: int) -> list[float]:
    if len(values) != len(EXPECTED_SEEDS) or replicates < 1000:
        raise ValueError("expected 30 seed rates and at least 1000 bootstrap replicates")
    rng = np.random.default_rng(seed)
    data = np.asarray(values, dtype=np.float64)
    indices = rng.integers(0, data.size, size=(replicates, data.size))
    low, high = np.quantile(data[indices].mean(axis=1), [0.025, 0.975])
    return [float(low), float(high)]


def _bootstrap_ratio(
    numerators: list[int], denominators: list[int], replicates: int, seed: int
) -> dict:
    """Seed-cluster bootstrap for a ratio of totals; zero-denominator seeds remain in resamples."""
    if len(numerators) != len(EXPECTED_SEEDS) or len(denominators) != len(EXPECTED_SEEDS) or replicates < 1000:
        raise ValueError("expected 30 seed clusters and at least 1000 bootstrap replicates")
    numerator = np.asarray(numerators, dtype=np.float64)
    denominator = np.asarray(denominators, dtype=np.float64)
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(numerator), size=(replicates, len(numerator)))
    numerator_totals = numerator[indices].sum(axis=1)
    denominator_totals = denominator[indices].sum(axis=1)
    valid = denominator_totals > 0
    if valid.mean() < 0.95:
        return {"ci": None, "valid_fraction": float(valid.mean())}
    ratios = numerator_totals[valid] / denominator_totals[valid]
    low, high = np.quantile(ratios, [0.025, 0.975])
    return {"ci": [float(low), float(high)], "valid_fraction": float(valid.mean())}


def _wilson(successes: int, total: int) -> list[float] | None:
    """Descriptive binomial interval; it does not replace seed-cluster inference."""
    if total <= 0:
        return None
    z = 1.959963984540054
    p = successes / total
    denominator = 1.0 + z * z / total
    center = (p + z * z / (2.0 * total)) / denominator
    margin = z * np.sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total)) / denominator
    return [float(max(0.0, center - margin)), float(min(1.0, center + margin))]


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
                "verifier_acceptance_rate_among_proposed": (
                    sum(row["accepted"] for row in selected) / sum(row["proposed"] for row in selected)
                    if sum(row["proposed"] for row in selected) else None
                ),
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
        rates = [row["verifier_acceptance_rate_among_tested"] for row in per_seed]
        requested_rates = [row["verifier_acceptance_rate_among_requested"] for row in per_seed]
        coverage_rates = [row["tested"] / row["tasks_requested"] for row in per_seed]
        valid_tested_rates = [rate for rate in rates if rate is not None]
        if not valid_tested_rates:
            raise ValueError("no independently tested null proposals across all seed clusters")
        pooled_tested = totals["tested"]
        pooled_accepted = totals["accepted"]
        pooled_proposed = totals["proposed"]
        requested = len(EXPECTED_SEEDS) * 20 * len(families)
        tested_ratio_bootstrap = _bootstrap_ratio(
            [row["accepted"] for row in per_seed],
            [row["tested"] for row in per_seed],
            bootstrap_replicates,
            20261225 + sum(map(ord, "+".join(families))),
        )
        false_acceptance_ratio_bootstrap = _bootstrap_ratio(
            [row["accepted"] for row in per_seed],
            [row["proposed"] for row in per_seed],
            bootstrap_replicates,
            20261226 + sum(map(ord, "+".join(families))),
        )
        return {
            "families": list(families),
            "tasks_requested": requested,
            "candidate_proposed": totals["proposed"],
            "discovery_abstained": totals["abstained"],
            "p_values_tested": pooled_tested,
            "p_values_unavailable": totals["unavailable"],
            "independent_verifier_accepts": pooled_accepted,
            "verifier_acceptance_rate_among_tested_pooled": pooled_accepted / pooled_tested,
            "seed_cluster_bootstrap_95_ci_ratio_of_tested_totals": tested_ratio_bootstrap["ci"],
            "seed_cluster_bootstrap_valid_fraction_ratio_of_tested_totals": tested_ratio_bootstrap["valid_fraction"],
            "verifier_acceptance_rate_among_requested_pooled": pooled_accepted / requested,
            "mean_seed_verifier_acceptance_rate_among_tested": float(np.mean(valid_tested_rates)),
            "seed_count_with_tested_proposals": len(valid_tested_rates),
            "seed_cluster_bootstrap_95_ci": (
                _bootstrap(rates, bootstrap_replicates,
                           20261222 + sum(map(ord, "+".join(families))))
                if all(rate is not None for rate in rates) else None
            ),
            "verifier_acceptance_rate_among_proposed_pooled": (
                pooled_accepted / pooled_proposed if pooled_proposed else None
            ),
            "wilson95_verifier_acceptance_rate_among_proposed_descriptive": _wilson(
                pooled_accepted, pooled_proposed
            ),
            "mean_seed_verifier_acceptance_rate_among_proposed": float(np.mean([
                row["verifier_acceptance_rate_among_proposed"] for row in per_seed
                if row["verifier_acceptance_rate_among_proposed"] is not None
            ])) if pooled_proposed else None,
            "seed_count_with_proposed_candidates": sum(row["proposed"] > 0 for row in per_seed),
            "seed_cluster_bootstrap_95_ci_verifier_acceptance_rate_among_proposed": false_acceptance_ratio_bootstrap["ci"],
            "seed_cluster_bootstrap_valid_fraction_verifier_acceptance_rate_among_proposed": false_acceptance_ratio_bootstrap["valid_fraction"],
            "mean_seed_verifier_acceptance_rate_among_requested": float(np.mean(requested_rates)),
            "seed_cluster_bootstrap_95_ci_among_requested": _bootstrap(
                requested_rates, bootstrap_replicates,
                20261223 + sum(map(ord, "+".join(families))),
            ),
            "mean_seed_independent_test_coverage": float(np.mean(coverage_rates)),
            "seed_cluster_bootstrap_95_ci_test_coverage": _bootstrap(
                coverage_rates, bootstrap_replicates,
                20261224 + sum(map(ord, "+".join(families))),
            ),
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
    combined_nulls = summarize(null_families)
    # Only known-null mechanisms support the false-acceptance interpretation.
    combined_nulls["false_acceptance_rate_among_proposed_pooled"] = (
        combined_nulls["verifier_acceptance_rate_among_proposed_pooled"]
    )
    combined_nulls["false_acceptance_rate_among_proposed_95_ci"] = (
        combined_nulls["seed_cluster_bootstrap_95_ci_verifier_acceptance_rate_among_proposed"]
    )
    combined_nulls["false_acceptance_rate_among_proposed_wilson95_descriptive"] = (
        combined_nulls["wilson95_verifier_acceptance_rate_among_proposed_descriptive"]
    )
    combined_nulls["per_seed_false_acceptance_rate_among_proposed"] = [
        {
            "seed": row["seed"],
            "rate": row["verifier_acceptance_rate_among_proposed"],
        }
        for row in combined_nulls["per_seed"]
    ]
    return {
        "seed_count": len(EXPECTED_SEEDS),
        "shard_count": len(rows),
        "expected_shard_count": len(EXPECTED_SEEDS) * len(FAMILIES),
        "seeds": list(EXPECTED_SEEDS),
        "bootstrap_replicates": bootstrap_replicates,
        "bootstrap_unit": "seed; tasks within seed remain clustered",
        "family_results": family_results,
        "combined_nulls": combined_nulls,
        "true_switch": family_results["true_switch"],
        "interpretation": (
            "These synthetic alternative-null mechanisms are separate stress "
            "families. Report each family and the combined nulls; do not treat "
            "the combined mixture as a universal false-acceptance estimate. The leaked "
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
