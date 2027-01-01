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
from scipy.stats import false_discovery_control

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
NULL_FAMILIES = (
    "homoskedastic_correlated",
    "heteroskedastic_independent",
    "heteroskedastic_correlated",
    "heavy_tail_contamination",
    "high_dimensional_selection",
)
MULTIPLICITY_METHOD = "by"
MULTIPLICITY_Q = 0.01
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
    "multiplicity_method": MULTIPLICITY_METHOD,
    "multiplicity_q_predeclared": MULTIPLICITY_Q,
    "multiplicity_family": "all finite candidate p-values across all seven generator families and all 30 seeds",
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
    p_value_rows = row.get("candidate_p_values")
    if not isinstance(p_value_rows, list) or len(p_value_rows) != row["tested"]:
        raise ValueError(f"{path}: candidate p-value records must match tested count")
    task_indices = []
    p_values = []
    for record in p_value_rows:
        if not isinstance(record, dict):
            raise ValueError(f"{path}: invalid candidate p-value record")
        task_index = record.get("task_index")
        p_value = record.get("p_value")
        if isinstance(task_index, bool) or not isinstance(task_index, int) or not 0 <= task_index < 20:
            raise ValueError(f"{path}: invalid p-value task index")
        if isinstance(p_value, bool) or not isinstance(p_value, (int, float)) or not np.isfinite(p_value) or not 0.0 <= p_value <= 1.0:
            raise ValueError(f"{path}: invalid candidate p-value")
        task_indices.append(task_index)
        p_values.append(float(p_value))
    if len(set(task_indices)) != len(task_indices):
        raise ValueError(f"{path}: duplicate candidate p-value task index")
    if row["accepted"] != sum(p_value < EXPECTED_PROTOCOL["alpha_predeclared"] for p_value in p_values):
        raise ValueError(f"{path}: accepted count disagrees with raw p-values")
    return {
        "seed": seeds[0],
        "family": families[0],
        "counts": row,
        "candidate_p_values": [
            {"task_index": task_index, "p_value": p_value}
            for task_index, p_value in zip(task_indices, p_values)
        ],
    }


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



def _p_value_calibration(
    p_values_by_family: dict[str, list[dict]],
    families: tuple[str, ...],
    bootstrap_replicates: int,
) -> dict:
    """Describe null p-value super-uniformity using seed-cluster uncertainty."""
    thresholds = (0.001, 0.01, 0.025, 0.05, 0.10, 0.50)
    rows = []
    for threshold_index, threshold in enumerate(thresholds):
        numerators = []
        denominators = []
        for seed in EXPECTED_SEEDS:
            selected = [
                record["p_value"]
                for family in families
                for record in p_values_by_family[family]
                if record["seed"] == seed
            ]
            numerators.append(sum(value <= threshold for value in selected))
            denominators.append(len(selected))
        total_tests = sum(denominators)
        false_rejections = sum(numerators)
        ratio_ci = (
            _bootstrap_ratio(
                numerators,
                denominators,
                bootstrap_replicates,
                20270101 + threshold_index + sum(map(ord, "+".join(families))),
            )
            if total_tests else {"ci": None, "valid_fraction": 0.0}
        )
        rows.append({
            "nominal_threshold": threshold,
            "tests": total_tests,
            "p_values_at_or_below_threshold": false_rejections,
            "empirical_cdf": false_rejections / total_tests if total_tests else None,
            "empirical_minus_nominal": (
                false_rejections / total_tests - threshold if total_tests else None
            ),
            "descriptive_wilson95": _wilson(false_rejections, total_tests),
            "seed_cluster_bootstrap95_ratio_of_totals": ratio_ci["ci"],
            "bootstrap_valid_fraction": ratio_ci["valid_fraction"],
            "seed_count_with_tested_p_values": sum(value > 0 for value in denominators),
        })
    return {
        "families": list(families),
        "interpretation": (
            "Calibration diagnostic only. For valid super-uniform null p-values, "
            "the population CDF should not exceed the nominal threshold. These "
            "finite-sample intervals do not certify validity or establish a gate pass."
        ),
        "thresholds": rows,
    }


def aggregate(paths: list[Path], bootstrap_replicates: int = 20000) -> dict:
    rows = [_load(path) for path in paths]
    keyed = {}
    p_values_by_family = {family: [] for family in FAMILIES}
    for row in rows:
        key = (row["seed"], row["family"])
        if key in keyed:
            raise ValueError(f"duplicate shard: {key}")
        keyed[key] = row["counts"]
        p_values_by_family[row["family"]].extend(
            {
                "seed": row["seed"],
                "task_index": record["task_index"],
                "p_value": record["p_value"],
            }
            for record in row["candidate_p_values"]
        )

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
    null_families = NULL_FAMILIES
    combined_nulls = summarize(null_families)
    combined_non_switch = summarize(tuple(f for f in FAMILIES if f != "true_switch"))

    ordered_p_value_records = [
        (family, record)
        for family in FAMILIES
        for record in sorted(
            p_values_by_family[family],
            key=lambda item: (item["seed"], item["task_index"]),
        )
    ]
    raw_p_values = np.asarray(
        [record["p_value"] for _, record in ordered_p_value_records],
        dtype=np.float64,
    )
    adjusted_p_values = (
        false_discovery_control(raw_p_values, method=MULTIPLICITY_METHOD)
        if raw_p_values.size else np.asarray([], dtype=np.float64)
    )
    adjusted_rejections_by_family = {family: 0 for family in FAMILIES}
    raw_tested_by_family = {family: 0 for family in FAMILIES}
    for (family, _record), adjusted in zip(ordered_p_value_records, adjusted_p_values):
        raw_tested_by_family[family] += 1
        if float(adjusted) < MULTIPLICITY_Q:
            adjusted_rejections_by_family[family] += 1
    total_adjusted_rejections = int(np.sum(adjusted_p_values < MULTIPLICITY_Q))
    null_adjusted_rejections = sum(
        adjusted_rejections_by_family[family] for family in NULL_FAMILIES
    )
    multiple_testing_diagnostic = {
        "method": "Benjamini-Yekutieli",
        "scipy_method": MULTIPLICITY_METHOD,
        "q_predeclared": MULTIPLICITY_Q,
        "family_scope": EXPECTED_PROTOCOL["multiplicity_family"],
        "raw_p_values_included": int(raw_p_values.size),
        "adjusted_rejections_total": total_adjusted_rejections,
        "adjusted_rejections_by_generator_family": adjusted_rejections_by_family,
        "tested_p_values_by_generator_family": raw_tested_by_family,
        "adjusted_rejections_in_strict_null_families": null_adjusted_rejections,
        "strict_null_p_value_calibration": {
            family: _p_value_calibration(p_values_by_family, (family,), 20000)
            for family in NULL_FAMILIES
        },
        "combined_strict_null_p_value_calibration": _p_value_calibration(
            p_values_by_family, NULL_FAMILIES, 20000
        ),
        "interpretation_limit": (
            "BY controls test-level FDR only if every true-null p-value is valid. "
            "The family-specific empirical CDF diagnostics are descriptive and do "
            "not certify super-uniformity. BY does not establish exact primitive "
            "recovery or structural FDR; smooth_nonlinear is an alternative for "
            "the conditional-mean test."
        ),
    }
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
        "combined_non_switch": combined_non_switch,
        "multiple_testing_diagnostic": multiple_testing_diagnostic,
        "true_switch": family_results["true_switch"],
        "interpretation": (
            "These synthetic alternative-null mechanisms are separate stress "
            "families. The strict null summary excludes smooth_nonlinear, which is a "
            "non-switch mean-effect alternative rather than a null for the verifier. "
            "Report the non-switch mixture separately. The leaked "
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
