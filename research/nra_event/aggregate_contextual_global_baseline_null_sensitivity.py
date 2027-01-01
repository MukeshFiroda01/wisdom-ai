"""Strict seed-cluster aggregation for paired G1 null-baseline sensitivity shards."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from research.nra_event.benchmark_contextual_alternative_nulls import FAMILIES

SEEDS = (20261231, *range(20270101, 20270130))
MODES = ("strict", "minimum_bic_global_baseline")
REQUIRED_COUNTS = ("requested", "proposed", "abstained", "tested", "unavailable", "accepted")


def _read(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    protocol = payload.get("protocol", {})
    seed = protocol.get("seed")
    if seed not in SEEDS:
        raise ValueError(f"{path}: unexpected seed {seed}")
    if protocol.get("tasks_per_family") != 20:
        raise ValueError(f"{path}: task count mismatch")
    if protocol.get("paired_training_and_validation_samples") is not True:
        raise ValueError(f"{path}: paired data declaration missing")
    if protocol.get("independent_validation_only") is not True:
        raise ValueError(f"{path}: independent validation declaration missing")
    if protocol.get("strict_rule_unchanged") is not True or protocol.get("diagnostic_is_not_gate_evidence") is not True:
        raise ValueError(f"{path}: diagnostic scope declaration missing")
    rows = {row.get("family"): row for row in payload.get("results", [])}
    if set(rows) != set(FAMILIES):
        raise ValueError(f"{path}: family coverage mismatch")
    clean = {}
    for family in FAMILIES:
        row = rows[family]
        if row.get("is_null_control") != (family != "true_switch"):
            raise ValueError(f"{path}: null label mismatch for {family}")
        modes = row.get("modes", {})
        clean[family] = {}
        for mode in MODES:
            values = modes.get(mode, {})
            counts = {}
            for field in REQUIRED_COUNTS:
                value = values.get(field)
                if type(value) is not int or not 0 <= value <= 20:
                    raise ValueError(f"{path}: invalid {family}.{mode}.{field}")
                counts[field] = value
            if counts["proposed"] + counts["abstained"] != 20:
                raise ValueError(f"{path}: proposal/abstention mismatch")
            if counts["tested"] + counts["unavailable"] != counts["proposed"]:
                raise ValueError(f"{path}: verifier accounting mismatch")
            if counts["accepted"] > counts["tested"]:
                raise ValueError(f"{path}: accepted exceeds tested")
            clean[family][mode] = counts
    return {"seed": seed, "families": clean}


def aggregate(paths: list[Path], replicates: int = 20000) -> dict:
    if replicates < 1000:
        raise ValueError("at least 1000 bootstrap replicates required")
    rows = [_read(path) for path in paths]
    keyed = {}
    for row in rows:
        if row["seed"] in keyed:
            raise ValueError(f"duplicate seed: {row['seed']}")
        keyed[row["seed"]] = row["families"]
    if set(keyed) != set(SEEDS):
        raise ValueError(f"seed coverage mismatch: missing={len(set(SEEDS)-set(keyed))}")
    rng = np.random.default_rng(20261229)
    draws = rng.integers(0, len(SEEDS), size=(replicates, len(SEEDS)))
    summary = {}
    for family in FAMILIES:
        summary[family] = {"is_null_control": family != "true_switch"}
        for mode in MODES:
            by_seed = [keyed[seed][family][mode] for seed in SEEDS]
            requested = np.asarray([x["accepted"] / x["requested"] for x in by_seed])
            proposal = np.asarray([x["proposed"] / x["requested"] for x in by_seed])
            tested = np.asarray([
                x["accepted"] / x["tested"] if x["tested"] else np.nan for x in by_seed
            ])
            boot = requested[draws].mean(axis=1)
            low, high = np.quantile(boot, [0.025, 0.975])
            summary[family][mode] = {
                "counts": {
                    key: int(sum(x[key] for x in by_seed))
                    for key in REQUIRED_COUNTS
                },
                "verifier_acceptance_rate_among_requested_mean": float(requested.mean()),
                "verifier_acceptance_rate_seed_bootstrap_95_ci": [float(low), float(high)],
                "proposal_rate_mean": float(proposal.mean()),
                "acceptance_rate_among_tested_pooled": (
                    sum(x["accepted"] for x in by_seed) / sum(x["tested"] for x in by_seed)
                    if sum(x["tested"] for x in by_seed) else None
                ),
                "seed_acceptance_rate_among_tested": [
                    None if np.isnan(v) else float(v) for v in tested
                ],
            }
        strict = summary[family]["strict"]["verifier_acceptance_rate_among_requested_mean"]
        diagnostic = summary[family]["minimum_bic_global_baseline"]["verifier_acceptance_rate_among_requested_mean"]
        summary[family]["diagnostic_minus_strict_verifier_acceptance_rate"] = diagnostic - strict
    return {
        "seed_count": len(SEEDS), "tasks_per_family": 20,
        "bootstrap_replicates": replicates, "bootstrap_unit": "seed",
        "families": summary,
        "gate_pass_claimed": False,
        "interpretation": "Paired diagnostic only. Null false-accept rates are reported per requested task; no default-rule change is authorized by this artifact.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("artifacts", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap-replicates", type=int, default=20000)
    args = parser.parse_args()
    result = aggregate(args.artifacts, args.bootstrap_replicates)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + chr(10), encoding="utf-8")
    print(json.dumps({"seed_count": result["seed_count"], "families": result["families"]}, indent=2))
