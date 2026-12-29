"""Seed-cluster aggregation for paired G1 global-baseline sensitivity shards."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

SEEDS = (20261231, *range(20270101, 20270130))
MODES = ("strict", "minimum_bic_global_baseline")
FIELDS = ("exact", "candidate")


def _load(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    protocol = payload.get("protocol", {})
    seed = protocol.get("seed")
    if seed not in SEEDS:
        raise ValueError(f"{path}: unexpected seed {seed}")
    if protocol.get("tasks_requested") != 20:
        raise ValueError(f"{path}: task count mismatch")
    if protocol.get("paired_same_generated_examples") is not True:
        raise ValueError(f"{path}: paired-example declaration missing")
    if protocol.get("strict_rule_unchanged") is not True:
        raise ValueError(f"{path}: strict rule declaration missing")
    if protocol.get("diagnostic_is_not_gate_evidence") is not True:
        raise ValueError(f"{path}: diagnostic scope declaration missing")
    modes = payload.get("modes")
    if not isinstance(modes, dict):
        raise ValueError(f"{path}: missing modes")
    clean = {}
    for mode in MODES:
        row = modes.get(mode)
        if not isinstance(row, dict):
            raise ValueError(f"{path}: missing mode {mode}")
        for field in FIELDS:
            value = row.get(field)
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 20:
                raise ValueError(f"{path}: invalid {mode}.{field}")
        if row["exact"] > row["candidate"]:
            raise ValueError(f"{path}: exact count exceeds candidates for {mode}")
        reasons = row.get("abstentions")
        if not isinstance(reasons, dict) or any(
            type(value) is not int or value < 0 for value in reasons.values()
        ):
            raise ValueError(f"{path}: invalid abstention reasons for {mode}")
        if sum(reasons.values()) != 20 - row["candidate"]:
            raise ValueError(f"{path}: candidate/abstention count mismatch for {mode}")
        clean[mode] = {field: row[field] for field in FIELDS}
    paired = payload.get("paired_outcomes")
    if not isinstance(paired, dict):
        raise ValueError(f"{path}: missing paired outcomes")
    names = ("strict_only_exact", "diagnostic_only_exact", "both_exact", "neither_exact")
    if any(type(paired.get(name)) is not int or paired[name] < 0 for name in names):
        raise ValueError(f"{path}: invalid paired outcome counts")
    if sum(paired[name] for name in names) != 20:
        raise ValueError(f"{path}: paired outcomes do not sum to 20")
    if paired["both_exact"] + paired["strict_only_exact"] != clean["strict"]["exact"]:
        raise ValueError(f"{path}: strict paired count mismatch")
    if paired["both_exact"] + paired["diagnostic_only_exact"] != clean["minimum_bic_global_baseline"]["exact"]:
        raise ValueError(f"{path}: diagnostic paired count mismatch")
    return {"seed": seed, "modes": clean, "paired": paired}


def aggregate(paths: list[Path], replicates: int = 20000) -> dict:
    if replicates < 1000:
        raise ValueError("at least 1000 bootstrap replicates required")
    rows = [_load(path) for path in paths]
    by_seed = {}
    for row in rows:
        if row["seed"] in by_seed:
            raise ValueError(f"duplicate seed: {row['seed']}")
        by_seed[row["seed"]] = row
    if set(by_seed) != set(SEEDS):
        raise ValueError(
            f"seed coverage mismatch: missing={len(set(SEEDS)-set(by_seed))}, "
            f"unexpected={len(set(by_seed)-set(SEEDS))}"
        )
    strict = np.asarray([by_seed[s]["modes"]["strict"]["exact"] / 20 for s in SEEDS])
    diagnostic = np.asarray([
        by_seed[s]["modes"]["minimum_bic_global_baseline"]["exact"] / 20 for s in SEEDS
    ])
    difference = diagnostic - strict
    rng = np.random.default_rng(20261229)
    draw = rng.integers(0, len(SEEDS), size=(replicates, len(SEEDS)))
    boot = difference[draw].mean(axis=1)
    low, high = np.quantile(boot, [0.025, 0.975])
    totals = {}
    for mode in MODES:
        totals[mode] = {
            field: int(sum(by_seed[s]["modes"][mode][field] for s in SEEDS))
            for field in FIELDS
        }
        totals[mode]["exact_recovery_rate_all_tasks"] = totals[mode]["exact"] / (20 * len(SEEDS))
        totals[mode]["candidate_rate_all_tasks"] = totals[mode]["candidate"] / (20 * len(SEEDS))
    paired_totals = {
        key: int(sum(by_seed[s]["paired"][key] for s in SEEDS))
        for key in ("strict_only_exact", "diagnostic_only_exact", "both_exact", "neither_exact")
    }
    return {
        "seed_count": len(SEEDS),
        "task_count": 20 * len(SEEDS),
        "bootstrap_replicates": replicates,
        "bootstrap_unit": "seed",
        "modes": totals,
        "paired_outcomes": paired_totals,
        "diagnostic_minus_strict_exact_recovery_rate": float(difference.mean()),
        "paired_seed_cluster_bootstrap_95_ci": [float(low), float(high)],
        "gate_pass_claimed": False,
        "scope": "diagnostic sensitivity only; strict discovery and frozen G1 criteria remain authoritative",
        "per_seed": [
            {"seed": s, "strict_exact_rate": float(strict[i]),
             "diagnostic_exact_rate": float(diagnostic[i]),
             "difference": float(difference[i])}
            for i, s in enumerate(SEEDS)
        ],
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
    print(json.dumps({key: result[key] for key in (
        "seed_count", "task_count", "modes", "paired_outcomes",
        "diagnostic_minus_strict_exact_recovery_rate",
        "paired_seed_cluster_bootstrap_95_ci",
    )}, indent=2))
