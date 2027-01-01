"""Paired strict-vs-ambiguous-baseline verifier audit across G1 null controls.

The two modes see identical training and independent validation samples. This
measures whether permitting an ambiguous global baseline changes proposal,
abstention, and independent-verifier false-accept behavior. It is diagnostic
only; strict discovery remains the official G1 procedure.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from research.nra_event.benchmark_contextual_alternative_nulls import FAMILIES, _sample
from research.nra_event.contextual_mean_verification import verify_contextual_mean_change
from research.nra_event.contextual_sparse_affine import (
    _discover_contextual_sparse_affine_map_with_global_model,
)

NULL_FAMILIES = tuple(name for name in FAMILIES if name != "true_switch")
MODES = (("strict", False), ("minimum_bic_global_baseline", True))


def run(seed: int, tasks_per_family: int = 20, train_size: int = 500,
        validation_size: int = 2000, noise: float = 0.04, alpha: float = 0.05,
        families: tuple[str, ...] = FAMILIES) -> dict:
    if type(seed) is not int or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    if type(tasks_per_family) is not int or tasks_per_family < 1:
        raise ValueError("tasks_per_family must be a positive integer")
    if train_size < 60 or validation_size < 40 or noise <= 0 or not 0 < alpha < 1:
        raise ValueError("invalid sample sizes, noise, or alpha")
    if not families or len(set(families)) != len(families) or any(f not in FAMILIES for f in families):
        raise ValueError("families must be a non-empty unique subset of predeclared families")

    rng = np.random.default_rng(seed)
    results = []
    for family in families:
        counts = {
            mode: {"requested": 0, "proposed": 0, "abstained": 0,
                   "global_fit_failed": 0, "tested": 0, "unavailable": 0,
                   "accepted": 0, "abstention_reasons": {}}
            for mode, _ in MODES
        }
        paired = {"both_proposed": 0, "strict_only_proposed": 0,
                  "diagnostic_only_proposed": 0, "neither_proposed": 0,
                  "both_accepted": 0, "strict_only_accepted": 0,
                  "diagnostic_only_accepted": 0, "neither_accepted": 0}
        for _ in range(tasks_per_family):
            xt, yt = _sample(rng, family, train_size, noise)
            xv, yv = _sample(rng, family, validation_size, noise)
            examples = [(row, (float(target),)) for row, target in zip(xt, yt)]
            outcomes = {}
            for mode, allow_ambiguous in MODES:
                row = counts[mode]
                row["requested"] += 1
                candidate, reason, global_model = _discover_contextual_sparse_affine_map_with_global_model(
                    examples, max_features=2, minimum_improvement_bic=6.0,
                    allow_ambiguous_global_baseline=allow_ambiguous,
                )
                proposed = candidate is not None and global_model is not None
                outcomes[mode] = {"proposed": proposed, "accepted": False}
                if global_model is None:
                    row["global_fit_failed"] += 1
                if not proposed:
                    row["abstained"] += 1
                    reasons = row["abstention_reasons"]
                    reasons[reason] = reasons.get(reason, 0) + 1
                    continue
                row["proposed"] += 1
                verification = verify_contextual_mean_change(
                    global_model, candidate, xv, yv, alpha=alpha, minimum_region_samples=20
                )
                p_value = verification.get("p_value")
                if p_value is None or not np.isfinite(float(p_value)):
                    row["unavailable"] += 1
                    continue
                row["tested"] += 1
                accepted = float(p_value) < alpha
                row["accepted"] += int(accepted)
                outcomes[mode]["accepted"] = accepted

            strict = outcomes["strict"]
            diagnostic = outcomes["minimum_bic_global_baseline"]
            proposal_pair = (strict["proposed"], diagnostic["proposed"])
            paired[
                "both_proposed" if proposal_pair == (True, True) else
                "strict_only_proposed" if proposal_pair == (True, False) else
                "diagnostic_only_proposed" if proposal_pair == (False, True) else
                "neither_proposed"
            ] += 1
            accepted_pair = (strict["accepted"], diagnostic["accepted"])
            paired[
                "both_accepted" if accepted_pair == (True, True) else
                "strict_only_accepted" if accepted_pair == (True, False) else
                "diagnostic_only_accepted" if accepted_pair == (False, True) else
                "neither_accepted"
            ] += 1

        for row in counts.values():
            row["proposal_rate"] = row["proposed"] / row["requested"]
            row["acceptance_rate_among_tested"] = row["accepted"] / row["tested"] if row["tested"] else None
            row["acceptance_rate_among_requested"] = row["accepted"] / row["requested"]
            row["unavailable_rate_among_proposed"] = row["unavailable"] / row["proposed"] if row["proposed"] else None
        results.append({
            "family": family,
            "is_null_control": family in NULL_FAMILIES,
            "modes": counts,
            "paired_outcomes": paired,
        })
    return {
        "protocol": {
            "seed": seed, "tasks_per_family": tasks_per_family,
            "train_size": train_size, "validation_size": validation_size,
            "noise_scale": noise, "alpha": alpha, "families": list(families),
            "max_features": 2, "minimum_improvement_bic": 6.0,
            "paired_training_and_validation_samples": True,
            "independent_validation_only": True,
            "strict_rule_unchanged": True,
            "diagnostic_is_not_gate_evidence": True,
            "null_families": list(NULL_FAMILIES),
        },
        "results": results,
        "limitations": [
            "Synthetic null families do not establish broad real-world false-discovery control.",
            "This sensitivity study is not a G1 pass and does not replace seed-clustered 30-seed calibration.",
            "The diagnostic mode must not replace strict mode based on proposal rate alone.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--tasks-per-family", type=int, default=20)
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--validation-size", type=int, default=2000)
    parser.add_argument("--noise", type=float, default=0.04)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.seed, args.tasks_per_family, args.train_size,
                 args.validation_size, args.noise, args.alpha)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + chr(10), encoding="utf-8")
    print(json.dumps(result, indent=2))
