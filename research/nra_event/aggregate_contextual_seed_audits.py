"""Strict aggregation for independently sharded G1 seed artifacts.

Missing or duplicate seeds are fatal by default. The script reports both
pooled counts and seed-cluster bootstrap intervals; it never treats tasks
within one generated seed as independent bootstrap units.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable

import numpy as np

EXPECTED_SEEDS = (20261231, *range(20270101, 20270130))
FAMILIES = ("true_switch", "variance_only", "variance_distinct_correlated")
COUNT_FIELDS = (
    "tasks_requested",
    "candidate_proposed",
    "discovery_abstained",
    "p_values_tested",
    "p_values_unavailable",
    "verifier_accepted",
    "full_mechanism_matches",
    "full_mechanism_recovered_after_verifier",
)


def load_seed_artifacts(paths: Iterable[Path]) -> list[dict]:
    records = []
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        seeds = data.get("seeds")
        if not isinstance(seeds, list) or len(seeds) != 1:
            raise ValueError(f"{path}: expected exactly one seed")
        records.append(data)
    return records


def _family_map(record: dict) -> dict[str, dict]:
    rows = record.get("families")
    if not isinstance(rows, list):
        raise ValueError("artifact is missing families")
    mapped = {row.get("family"): row for row in rows}
    if len(mapped) != len(rows) or set(mapped) != set(FAMILIES):
        raise ValueError("artifact family set is incomplete or duplicated")
    return mapped


def _seed_rate(row: dict, numerator: str, denominator: str) -> float:
    den = row.get(denominator)
    num = row.get(numerator)
    if not isinstance(num, int) or not isinstance(den, int) or den <= 0:
        raise ValueError(f"invalid count fields: {numerator}/{denominator}")
    return num / den


def _bootstrap_interval(values: list[float], replicates: int, seed: int) -> list[float]:
    if not values or replicates < 1000:
        raise ValueError("at least one seed and 1000 bootstrap replicates are required")
    rng = np.random.default_rng(seed)
    data = np.asarray(values, dtype=np.float64)
    indices = rng.integers(0, data.size, size=(replicates, data.size))
    means = data[indices].mean(axis=1)
    low, high = np.quantile(means, [0.025, 0.975])
    return [float(low), float(high)]


def aggregate_records(
    records: list[dict],
    *,
    expected_seeds: tuple[int, ...] = EXPECTED_SEEDS,
    bootstrap_replicates: int = 20000,
    bootstrap_seed: int = 20261222,
) -> dict:
    by_seed: dict[int, dict] = {}
    for record in records:
        seeds = record.get("seeds")
        if not isinstance(seeds, list) or len(seeds) != 1 or not isinstance(seeds[0], int):
            raise ValueError("each artifact must contain exactly one integer seed")
        seed = seeds[0]
        if seed in by_seed:
            raise ValueError(f"duplicate seed artifact: {seed}")
        by_seed[seed] = record

    expected = set(expected_seeds)
    actual = set(by_seed)
    missing = sorted(expected - actual)
    unexpected = sorted(actual - expected)
    if missing or unexpected:
        raise ValueError(f"seed coverage mismatch; missing={missing}, unexpected={unexpected}")

    mapped = {seed: _family_map(by_seed[seed]) for seed in expected_seeds}
    for family in FAMILIES:
        reference_tasks = None
        for seed in expected_seeds:
            row = mapped[seed][family]
            for field in COUNT_FIELDS:
                value = row.get(field)
                if value is not None and (not isinstance(value, int) or value < 0):
                    raise ValueError(f"seed {seed} family {family}: invalid {field}")
            if reference_tasks is None:
                reference_tasks = row["tasks_requested"]
            if row["tasks_requested"] != reference_tasks:
                raise ValueError(f"inconsistent task count for {family}")

    def summarize(family_names: tuple[str, ...], numerator: str, denominator: str) -> dict:
        per_seed = []
        totals = {field: 0 for field in COUNT_FIELDS}
        for seed in expected_seeds:
            selected = [mapped[seed][name] for name in family_names]
            num = sum(row[numerator] for row in selected)
            den = sum(row[denominator] for row in selected)
            if den <= 0:
                raise ValueError(f"seed {seed}: zero denominator")
            per_seed.append(num / den)
            for field in COUNT_FIELDS:
                totals[field] += sum(row.get(field) or 0 for row in selected)
        pooled_num = totals[numerator]
        pooled_den = totals[denominator]
        return {
            "families": list(family_names),
            "pooled_numerator": pooled_num,
            "pooled_denominator": pooled_den,
            "pooled_rate": pooled_num / pooled_den if pooled_den else None,
            "mean_seed_rate": float(np.mean(per_seed)),
            "seed_cluster_bootstrap_95_ci": _bootstrap_interval(
                per_seed, bootstrap_replicates, bootstrap_seed + sum(map(ord, "+".join(family_names)))
            ),
            "per_seed_rates": per_seed,
            "counts": totals,
        }

    return {
        "seed_count": len(expected_seeds),
        "seeds": list(expected_seeds),
        "bootstrap_replicates": bootstrap_replicates,
        "bootstrap_unit": "seed; tasks within each seed remain clustered",
        "families": {
            "true_switch_full_recovery": summarize(
                ("true_switch",), "full_mechanism_recovered_after_verifier", "tasks_requested"
            ),
            "variance_only_false_acceptance": summarize(
                ("variance_only",), "verifier_accepted", "p_values_tested"
            ),
            "correlated_variance_null_false_acceptance": summarize(
                ("variance_distinct_correlated",), "verifier_accepted", "p_values_tested"
            ),
            "combined_null_false_acceptance": summarize(
                ("variance_only", "variance_distinct_correlated"), "verifier_accepted", "p_values_tested"
            ),
        },
        "interpretation": (
            "Pooled rates and mean seed rates answer different estimands. "
            "The seed-cluster bootstrap interval is computed over per-seed rates. "
            "This report does not itself determine gate passage."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("artifacts", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap-replicates", type=int, default=20000)
    args = parser.parse_args()
    result = aggregate_records(
        load_seed_artifacts(args.artifacts),
        bootstrap_replicates=args.bootstrap_replicates,
    )
    rendered = json.dumps(result, indent=2, allow_nan=False) + "\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered, encoding="utf-8")
    print(json.dumps({
        "seed_count": result["seed_count"],
        "combined_null": result["families"]["combined_null_false_acceptance"]["pooled_rate"],
        "true_switch_recovery": result["families"]["true_switch_full_recovery"]["pooled_rate"],
    }, indent=2))


if __name__ == "__main__":
    main()
