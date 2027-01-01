"""Paired diagnostic: strict versus ambiguous pooled-global baseline for G1.

Only allow_ambiguous_global_baseline changes. Regional sparse fits, ambiguity
checks, BIC improvement floor, seeds, samples, and independent verifier remain
unchanged. Exploratory pilot; not a replacement for the frozen G1 audit.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from research.nra_event.benchmark_contextual_alternative_nulls import _sample

# Keep this paired pilot's original seven-family scope explicit. The newer
# 64-dimensional wide_null_selection stress family belongs to the separate
# alternative-null audit; silently importing its expanded family list here
# would change this pilot's protocol and desynchronise its strict aggregator.
FAMILIES = (
    "true_switch",
    "homoskedastic_correlated",
    "heteroskedastic_independent",
    "heteroskedastic_correlated",
    "smooth_nonlinear",
    "heavy_tail_contamination",
    "high_dimensional_selection",
)
from research.nra_event.benchmark_contextual_mechanism_recovery import mechanism_recovery
from research.nra_event.contextual_mean_verification import verify_contextual_mean_change
from research.nra_event.contextual_sparse_affine import (
    _discover_contextual_sparse_affine_map_with_global_model,
)

PILOT_SEEDS = tuple(range(20271201, 20271211))
TASKS_PER_FAMILY = 5
TRAIN_SIZE = 500
VALIDATION_SIZE = 2000
ALPHA = 0.05


def _attempt(examples, validation_x, validation_y, allow_ambiguous):
    candidate, reason, global_model = _discover_contextual_sparse_affine_map_with_global_model(
        examples,
        max_features=2,
        minimum_improvement_bic=6.0,
        allow_ambiguous_global_baseline=allow_ambiguous,
    )
    accepted = False
    p_value = None
    if candidate is not None and global_model is not None:
        result = verify_contextual_mean_change(
            global_model, candidate, validation_x, validation_y,
            alpha=ALPHA, minimum_region_samples=20,
        )
        raw_p = result.get("p_value")
        if raw_p is not None and np.isfinite(float(raw_p)):
            p_value = float(raw_p)
            accepted = p_value < ALPHA
    return candidate, reason, accepted, p_value


def run(seeds=PILOT_SEEDS, tasks_per_family=TASKS_PER_FAMILY):
    if (
        not seeds
        or any(type(seed) is not int for seed in seeds)
        or len(set(seeds)) != len(seeds)
        or type(tasks_per_family) is not int
        or tasks_per_family < 1
    ):
        raise ValueError("seeds must be unique integers and tasks_per_family a positive integer")
    per_family = []
    per_seed = []
    for family in FAMILIES:
        paired_rows = []
        for seed in seeds:
            rng = np.random.default_rng(seed * 1009 + FAMILIES.index(family))
            counts = {
                "strict": {"proposed": 0, "abstained": 0, "verifier_tested": 0,
                           "verifier_accepted": 0, "exact_recovery": 0},
                "permissive_global": {"proposed": 0, "abstained": 0, "verifier_tested": 0,
                                      "verifier_accepted": 0, "exact_recovery": 0},
            }
            reasons = {"strict": {}, "permissive_global": {}}
            for _ in range(tasks_per_family):
                xt, yt = _sample(rng, family, TRAIN_SIZE, 0.04)
                xv, yv = _sample(rng, family, VALIDATION_SIZE, 0.04)
                examples = [(row, (float(target),)) for row, target in zip(xt, yt)]
                for label, allow in (("strict", False), ("permissive_global", True)):
                    candidate, reason, accepted, p_value = _attempt(
                        examples, xv, yv, allow
                    )
                    row = counts[label]
                    if candidate is None:
                        row["abstained"] += 1
                        reasons[label][reason] = reasons[label].get(reason, 0) + 1
                    else:
                        row["proposed"] += 1
                        row["verifier_tested"] += int(p_value is not None)
                        row["verifier_accepted"] += int(accepted)
                        if family == "true_switch":
                            row["exact_recovery"] += int(
                                mechanism_recovery(candidate)["exact_mechanism_recovered"]
                            )
            paired_rows.append({
                "seed": seed,
                "counts": counts,
                "abstention_reasons": reasons,
            })
            per_seed.append({"family": family, **paired_rows[-1]})
        requested = len(seeds) * tasks_per_family
        aggregate = {}
        for label in ("strict", "permissive_global"):
            totals = {
                key: sum(row["counts"][label][key] for row in paired_rows)
                for key in ("proposed", "abstained", "verifier_tested",
                            "verifier_accepted", "exact_recovery")
            }
            reason_totals = {}
            for row in paired_rows:
                for reason, count in row["abstention_reasons"][label].items():
                    reason_totals[reason] = reason_totals.get(reason, 0) + count
            aggregate[label] = {
                **totals,
                "proposal_rate": totals["proposed"] / requested,
                "verifier_acceptance_rate_among_requested": totals["verifier_accepted"] / requested,
                "verifier_acceptance_rate_among_proposed": (
                    totals["verifier_accepted"] / totals["proposed"] if totals["proposed"] else None
                ),
                "exact_recovery_rate_among_requested": (
                    totals["exact_recovery"] / requested if family == "true_switch" else None
                ),
                "abstention_reasons": reason_totals,
            }
        per_family.append({
            "family": family,
            "is_null_control": family != "true_switch",
            "tasks_requested": requested,
            "strict": aggregate["strict"],
            "permissive_global": aggregate["permissive_global"],
            "paired_differences": {
                "additional_proposals": aggregate["permissive_global"]["proposed"] - aggregate["strict"]["proposed"],
                "additional_verifier_accepts": aggregate["permissive_global"]["verifier_accepted"] - aggregate["strict"]["verifier_accepted"],
                "additional_exact_recoveries": aggregate["permissive_global"]["exact_recovery"] - aggregate["strict"]["exact_recovery"],
            },
        })
    return {
        "protocol": {
            "purpose": "exploratory paired abstention diagnostic; not a G1 gate audit",
            "seeds": list(seeds),
            "tasks_per_family_per_seed": tasks_per_family,
            "families": list(FAMILIES),
            "train_size": TRAIN_SIZE,
            "validation_size": VALIDATION_SIZE,
            "noise": 0.04,
            "max_features": 2,
            "minimum_improvement_bic": 6.0,
            "alpha": ALPHA,
            "only_changed_parameter": "allow_ambiguous_global_baseline: false vs true",
            "regional_fit_ambiguity": "strict and unchanged",
            "bootstrap_unit": "seed",
        },
        "per_family": per_family,
        "per_seed": per_seed,
        "interpretation": (
            "A useful change must recover more true-switch mechanisms without increasing "
            "independent verifier false accepts on any null family. This pilot is too small "
            "to establish the frozen <=1% false-acceptance floor."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=list(PILOT_SEEDS))
    parser.add_argument("--tasks-per-family", type=int, default=TASKS_PER_FAMILY)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = run(tuple(args.seeds), args.tasks_per_family)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
