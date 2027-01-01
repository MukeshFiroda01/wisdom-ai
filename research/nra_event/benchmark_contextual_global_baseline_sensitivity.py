"""Paired diagnostic for ambiguous global-baseline abstention in G1.

This does not change the official discovery rule or acceptance threshold. It
compares the current strict global-fit requirement with the already-supported
minimum-BIC diagnostic baseline on identical generated tasks.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from research.nra_event.benchmark_contextual_alternative_nulls import _sample
from research.nra_event.benchmark_contextual_mechanism_recovery import mechanism_recovery
from research.nra_event.contextual_sparse_affine import (
    _discover_contextual_sparse_affine_map_with_global_model,
)


def run(seed: int, tasks: int = 20, train_size: int = 500) -> dict:
    if tasks < 1 or train_size < 60:
        raise ValueError("tasks must be positive and train_size >= 60")
    rng = np.random.default_rng(seed)
    modes = {
        "strict": {"exact": 0, "candidate": 0, "abstentions": {}},
        "minimum_bic_global_baseline": {"exact": 0, "candidate": 0, "abstentions": {}},
    }
    paired = {"strict_only_exact": 0, "diagnostic_only_exact": 0, "both_exact": 0,
              "neither_exact": 0, "strict_global_fit_failed": 0,
              "diagnostic_global_fit_failed": 0}
    for _ in range(tasks):
        x, y = _sample(rng, "true_switch", train_size, 0.04)
        examples = [(row, (float(target),)) for row, target in zip(x, y)]
        outcomes = {}
        for name, allow_ambiguous in (
            ("strict", False),
            ("minimum_bic_global_baseline", True),
        ):
            candidate, reason, global_model = _discover_contextual_sparse_affine_map_with_global_model(
                examples, max_features=2, minimum_improvement_bic=6.0,
                allow_ambiguous_global_baseline=allow_ambiguous,
            )
            exact = bool(mechanism_recovery(candidate)["exact_mechanism_recovered"])
            outcomes[name] = exact
            modes[name]["exact"] += int(exact)
            modes[name]["candidate"] += int(candidate is not None)
            if candidate is None:
                reasons = modes[name]["abstentions"]
                reasons[reason] = reasons.get(reason, 0) + 1
            if global_model is None:
                paired["strict_global_fit_failed" if name == "strict"
                       else "diagnostic_global_fit_failed"] += 1
        strict = outcomes["strict"]
        diagnostic = outcomes["minimum_bic_global_baseline"]
        if strict and diagnostic:
            paired["both_exact"] += 1
        elif strict:
            paired["strict_only_exact"] += 1
        elif diagnostic:
            paired["diagnostic_only_exact"] += 1
        else:
            paired["neither_exact"] += 1
    return {
        "protocol": {
            "seed": seed, "tasks_requested": tasks, "train_size": train_size,
            "generator": "true_switch",
            "paired_same_generated_examples": True,
            "strict_rule_unchanged": True,
            "diagnostic_only_change": "allow_ambiguous_global_baseline=True",
            "minimum_improvement_bic": 6.0,
            "ambiguity_delta_bic": 2.0,
            "frozen_gate_floor": 0.99,
            "diagnostic_is_not_gate_evidence": True,
        },
        "modes": {
            name: {**values, "exact_recovery_rate": values["exact"] / tasks,
                   "candidate_rate": values["candidate"] / tasks}
            for name, values in modes.items()
        },
        "paired_outcomes": paired,
        "interpretation": "Sensitivity diagnostic only; the official strict mode remains authoritative.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--tasks", type=int, default=20)
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.seed, args.tasks, args.train_size)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
