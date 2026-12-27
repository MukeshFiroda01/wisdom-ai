"""Aggregate paired G1 global-abstention seed shards without losing seed clustering."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

import numpy as np

FAMILIES = (
    "true_switch",
    "homoskedastic_correlated",
    "heteroskedastic_independent",
    "heteroskedastic_correlated",
    "smooth_nonlinear",
    "heavy_tail_contamination",
    "high_dimensional_selection",
)


class _DuplicateJSONKeyError(ValueError):
    """Raised when a shard JSON object repeats a key."""


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateJSONKeyError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def _bootstrap_ratio(
    numerators: np.ndarray,
    denominators: np.ndarray,
    *,
    replicates: int,
    rng: np.random.Generator,
) -> dict:
    numerators = np.asarray(numerators, dtype=np.float64)
    denominators = np.asarray(denominators, dtype=np.float64)
    if (
        numerators.ndim != 1 or denominators.ndim != 1
        or len(numerators) == 0 or len(numerators) != len(denominators)
        or not np.all(np.isfinite(numerators))
        or not np.all(np.isfinite(denominators))
        or np.any(numerators < 0) or np.any(denominators < 0)
        or np.any(numerators > denominators)
        or type(replicates) is not int or replicates < 1
    ):
        raise ValueError("bootstrap ratio requires paired finite non-negative counts with numerator <= denominator")
    indices = rng.integers(0, len(numerators), size=(replicates, len(numerators)))
    sampled_num = numerators[indices].sum(axis=1)
    sampled_den = denominators[indices].sum(axis=1)
    valid = sampled_den > 0
    valid_fraction = float(valid.mean())
    if valid_fraction < 0.95:
        return {
            "seed_cluster_bootstrap_95_ci": None,
            "valid_replicates": int(valid.sum()),
            "requested_replicates": replicates,
            "valid_denominator_fraction": valid_fraction,
            "interval_defined": False,
            "undefined_reason": "fewer than 95% of seed-cluster bootstrap draws have a positive denominator",
        }
    rates = sampled_num[valid] / sampled_den[valid]
    return {
        "seed_cluster_bootstrap_95_ci": [float(x) for x in np.quantile(rates, [0.025, 0.975])],
        "valid_replicates": int(valid.sum()),
        "requested_replicates": replicates,
        "valid_denominator_fraction": valid_fraction,
        "interval_defined": True,
        "undefined_reason": None,
    }


def aggregate_shards(
    shard_paths: Sequence[Path],
    expected_seeds: Sequence[int],
    *,
    bootstrap_replicates: int = 20000,
) -> dict:
    if len(expected_seeds) < 2 or len(set(expected_seeds)) != len(expected_seeds):
        raise ValueError("expected seeds must contain at least two unique values")
    if bootstrap_replicates < 1000:
        raise ValueError("at least 1000 bootstrap replicates are required")

    if any(type(seed) is not int for seed in expected_seeds):
        raise ValueError("expected seeds must be integers")
    by_seed = {}
    reference_protocol = None
    for path in shard_paths:
        try:
            payload = json.loads(
                path.read_text(encoding="utf-8"),
                object_pairs_hook=_unique_json_object,
            )
        except (OSError, json.JSONDecodeError, _DuplicateJSONKeyError) as exc:
            raise ValueError(f"{path.name}: invalid shard JSON: {exc}") from exc
        if not isinstance(payload, dict):
            raise ValueError(f"{path.name}: shard root must be an object")
        protocol = payload.get("protocol")
        if not isinstance(protocol, dict):
            raise ValueError(f"{path.name}: protocol must be an object")
        seeds = protocol.get("seeds", [])
        if (
            not isinstance(seeds, list) or len(seeds) != 1
            or type(seeds[0]) is not int
        ):
            raise ValueError(f"{path.name}: expected exactly one integer seed in shard")
        seed = seeds[0]
        if seed in by_seed:
            raise ValueError(f"duplicate seed shard: {seed}")
        tasks = protocol.get("tasks_per_family_per_seed")
        if type(tasks) is not int or tasks < 1:
            raise ValueError(f"{path.name}: tasks_per_family_per_seed must be a positive integer")
        comparable_protocol = {key: value for key, value in protocol.items() if key != "seeds"}
        if reference_protocol is None:
            reference_protocol = comparable_protocol
        elif comparable_protocol != reference_protocol:
            raise ValueError(f"{path.name}: shard protocol differs from other seeds")
        rows = payload.get("per_seed", [])
        if not isinstance(rows, list) or len(rows) != len(FAMILIES):
            raise ValueError(f"{path.name}: expected {len(FAMILIES)} per-seed family rows")
        if any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"{path.name}: each per-seed family row must be an object")
        mapped = {row.get("family"): row for row in rows}
        if set(mapped) != set(FAMILIES) or any(type(row.get("seed")) is not int or row["seed"] != seed for row in rows):
            raise ValueError(f"{path.name}: family/seed identity mismatch")
        for family, row in mapped.items():
            counts_by_method = row.get("counts")
            reasons_by_method = row.get("abstention_reasons")
            if not isinstance(counts_by_method, dict) or not isinstance(reasons_by_method, dict):
                raise ValueError(f"{path.name}: {family} is missing counts or abstention reasons")
            for method in ("strict", "permissive_global"):
                counts = counts_by_method.get(method)
                if not isinstance(counts, dict):
                    raise ValueError(f"{path.name}: {family}/{method} counts must be an object")
                required_counts = ("proposed", "abstained", "verifier_tested", "verifier_accepted", "exact_recovery")
                if any(type(counts.get(key)) is not int or counts[key] < 0 for key in required_counts):
                    raise ValueError(f"{path.name}: {family}/{method} counts must be non-negative integers")
                if (
                    counts["proposed"] + counts["abstained"] != tasks
                    or counts["verifier_tested"] > counts["proposed"]
                    or counts["verifier_accepted"] > counts["verifier_tested"]
                    or counts["exact_recovery"] > counts["proposed"]
                    or (family != "true_switch" and counts["exact_recovery"] != 0)
                ):
                    raise ValueError(f"{path.name}: {family}/{method} counts violate task/proposal/verifier/family bounds")
                reasons = reasons_by_method.get(method)
                if not isinstance(reasons, dict) or any(type(value) is not int or value < 0 for value in reasons.values()):
                    raise ValueError(f"{path.name}: {family}/{method} abstention reasons must be non-negative integer counts")
                if sum(reasons.values()) != counts["abstained"]:
                    raise ValueError(f"{path.name}: {family}/{method} abstention reasons do not sum to abstained")
        by_seed[seed] = {"protocol": protocol, "families": mapped}

    missing = sorted(set(expected_seeds) - set(by_seed))
    extra = sorted(set(by_seed) - set(expected_seeds))
    if missing or extra:
        raise ValueError(f"seed coverage mismatch; missing={missing}, extra={extra}")

    first_protocol = by_seed[int(expected_seeds[0])]["protocol"]
    tasks_per_family = int(first_protocol["tasks_per_family_per_seed"])
    rng = np.random.default_rng(20271223)
    family_results = []
    for family in FAMILIES:
        family_result = {"family": family, "is_null_control": family != "true_switch"}
        for method in ("strict", "permissive_global"):
            per_seed = []
            for seed in expected_seeds:
                row = by_seed[int(seed)]["families"][family]
                counts = row["counts"][method]
                per_seed.append({
                    "seed": int(seed),
                    "tasks_requested": tasks_per_family,
                    **{key: int(counts[key]) for key in (
                        "proposed", "abstained", "verifier_tested",
                        "verifier_accepted", "exact_recovery"
                    )},
                    "abstention_reasons": row["abstention_reasons"][method],
                })
            total = {
                key: sum(row[key] for row in per_seed)
                for key in ("proposed", "abstained", "verifier_tested", "verifier_accepted", "exact_recovery")
            }
            result = {
                **total,
                "tasks_requested": tasks_per_family * len(expected_seeds),
                "proposal_rate": total["proposed"] / (tasks_per_family * len(expected_seeds)),
                "verifier_acceptance_rate_among_tested": (
                    total["verifier_accepted"] / total["verifier_tested"]
                    if total["verifier_tested"] else None
                ),
                "per_seed": per_seed,
            }
            result.update(_bootstrap_ratio(
                np.asarray([row["verifier_accepted"] for row in per_seed], dtype=float),
                np.asarray([row["verifier_tested"] for row in per_seed], dtype=float),
                replicates=bootstrap_replicates, rng=rng,
            ))
            if family == "true_switch":
                result["exact_recovery_rate_among_requested"] = (
                    total["exact_recovery"] / result["tasks_requested"]
                )
                result["exact_recovery_seed_cluster_bootstrap_95_ci"] = _bootstrap_ratio(
                    np.asarray([row["exact_recovery"] for row in per_seed], dtype=float),
                    np.asarray([row["tasks_requested"] for row in per_seed], dtype=float),
                    replicates=bootstrap_replicates, rng=rng,
                )["seed_cluster_bootstrap_95_ci"]
            family_result[method] = result
        family_result["paired_permissive_minus_strict"] = {}
        for key in ("proposed", "verifier_accepted", "exact_recovery"):
            diffs = np.asarray([
                by_seed[int(seed)]["families"][family]["counts"]["permissive_global"][key]
                - by_seed[int(seed)]["families"][family]["counts"]["strict"][key]
                for seed in expected_seeds
            ], dtype=float)
            draws = diffs[rng.integers(0, len(diffs), size=(bootstrap_replicates, len(diffs)))].mean(axis=1)
            family_result["paired_permissive_minus_strict"][key] = {
                "mean_per_seed_difference": float(diffs.mean()),
                "seed_cluster_bootstrap_95_ci": [float(x) for x in np.quantile(draws, [0.025, 0.975])],
            }
        family_results.append(family_result)

    null_families = [row for row in family_results if row["is_null_control"]]
    combined = {}
    for method in ("strict", "permissive_global"):
        seed_num, seed_den, seed_all_den = [], [], []
        total_num = total_den = 0
        per_seed_task_denominator = tasks_per_family * len(null_families)
        for seed in expected_seeds:
            num = den = 0
            for family in null_families:
                counts = by_seed[int(seed)]["families"][family["family"]]["counts"][method]
                num += int(counts["verifier_accepted"])
                den += int(counts["verifier_tested"])
            seed_num.append(num)
            seed_den.append(den)
            seed_all_den.append(per_seed_task_denominator)
            total_num += num
            total_den += den
        tasks_requested = len(expected_seeds) * per_seed_task_denominator
        combined[method] = {
            "null_families": [row["family"] for row in null_families],
            "tasks_requested": tasks_requested,
            "verifier_accepted": total_num,
            "verifier_tested": total_den,
            "verifier_coverage_rate": total_den / tasks_requested if tasks_requested else None,
            "false_acceptance_rate_among_tested": total_num / total_den if total_den else None,
            "false_acceptance_rate_among_all_null_tasks": total_num / tasks_requested if tasks_requested else None,
            "per_seed": [
                {
                    "seed": int(seed),
                    "tasks_requested": int(all_den),
                    "accepted": int(num),
                    "tested": int(den),
                    "verifier_coverage_rate": float(den / all_den) if all_den else None,
                    "false_acceptance_rate_among_tested": float(num / den) if den else None,
                    "false_acceptance_rate_among_all_null_tasks": float(num / all_den) if all_den else None,
                }
                for seed, num, den, all_den in zip(expected_seeds, seed_num, seed_den, seed_all_den)
            ],
        }
        tested_ci = _bootstrap_ratio(
            np.asarray(seed_num, dtype=float), np.asarray(seed_den, dtype=float),
            replicates=bootstrap_replicates, rng=rng,
        )
        all_tasks_ci = _bootstrap_ratio(
            np.asarray(seed_num, dtype=float), np.asarray(seed_all_den, dtype=float),
            replicates=bootstrap_replicates, rng=rng,
        )
        combined[method]["false_acceptance_among_tested_seed_cluster_ci"] = tested_ci["seed_cluster_bootstrap_95_ci"]
        combined[method]["false_acceptance_among_all_null_tasks_seed_cluster_ci"] = all_tasks_ci["seed_cluster_bootstrap_95_ci"]

    return {
        "protocol": {
            "seeds": [int(x) for x in expected_seeds],
            "seed_count": len(expected_seeds),
            "tasks_per_family_per_seed": tasks_per_family,
            "families": list(FAMILIES),
            "bootstrap_replicates": bootstrap_replicates,
            "bootstrap_unit": "seed; tasks within seed remain clustered",
            "only_changed_parameter": "allow_ambiguous_global_baseline: false vs true",
        },
        "family_results": family_results,
        "combined_nulls": combined,
        "interpretation": (
            "Exploratory paired diagnostic only. A useful permissive fallback must increase true-switch recovery "
            "without increasing false accepts on null families. This pilot does not replace the frozen G1 audit."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--bootstrap-replicates", type=int, default=20000)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    paths = sorted(args.input_dir.glob("g1-global-abstention-seed-*.json"))
    result = aggregate_shards(paths, args.seeds, bootstrap_replicates=args.bootstrap_replicates)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
