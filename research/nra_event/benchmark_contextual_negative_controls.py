"""Negative controls for context-gated sparse affine discovery.

These controls deliberately contain no hard context switch. They test whether
the learner mistakes smooth curvature or a context-dependent noise scale for
two distinct affine mechanisms. Acceptance is reported, never assumed to be a
failure-free result.
"""
from __future__ import annotations

import argparse
import json
from math import sqrt
from statistics import mean

import numpy as np

from research.nra_event.contextual_sparse_affine import (
    discover_contextual_sparse_affine_map,
)


def _wilson(successes: int, trials: int, z: float = 1.959963984540054) -> list[float] | None:
    """Two-sided Wilson score interval for a binomial task-level rate."""
    if trials <= 0:
        return None
    rate = successes / trials
    denominator = 1.0 + z * z / trials
    center = (rate + z * z / (2.0 * trials)) / denominator
    margin = (
        z
        * sqrt(rate * (1.0 - rate) / trials + z * z / (4.0 * trials * trials))
        / denominator
    )
    return [max(0.0, center - margin), min(1.0, center + margin)]


def run(tasks: int = 3, seed: int = 20261218) -> dict:
    if tasks < 1:
        raise ValueError("tasks must be positive")
    rng = np.random.default_rng(seed)
    results = []
    for scenario in ("smooth_nonlinear_no_gate", "linear_heteroscedastic_noise"):
        accepted = 0
        selected_gates: list[int] = []
        squared_errors: list[float] = []
        for _ in range(tasks):
            x = rng.normal(size=(320, 5))
            if scenario == "smooth_nonlinear_no_gate":
                clean = np.sin(1.25 * x[:, 1]) + 0.35 * x[:, 2] ** 2
                observed = clean + rng.normal(scale=0.04, size=len(x))
            else:
                clean = 0.8 + 1.1 * x[:, 1] - 0.6 * x[:, 3]
                scale = np.where(x[:, 0] <= 0.0, 0.025, 0.30)
                observed = clean + rng.normal(scale=scale, size=len(x))

            examples = [(row, (target,)) for row, target in zip(x[:220], observed[:220])]
            model = discover_contextual_sparse_affine_map(
                examples,
                max_features=2,
                minimum_improvement_bic=6.0,
            )
            if model is None:
                continue
            accepted += 1
            selected_gates.append(model.context_feature)
            squared_errors.extend(
                (model.apply(row)[0] - target) ** 2
                for row, target in zip(x[220:], clean[220:])
            )

        results.append({
            "scenario": scenario,
            "true_hard_context_switch": False,
            "tasks": tasks,
            "false_contextual_acceptances": accepted,
            "false_acceptance_rate": accepted / tasks,
            "false_acceptance_wilson_95": _wilson(accepted, tasks),
            "selected_gate_feature_counts": {
                str(feature): selected_gates.count(feature)
                for feature in sorted(set(selected_gates))
            },
            "heldout_rmse_against_clean_function_when_accepted": (
                float(np.sqrt(mean(squared_errors))) if squared_errors else None
            ),
        })

    return {
        "seed": seed,
        "train_examples_per_task": 220,
        "heldout_examples_per_task": 100,
        "input_dimensions": 5,
        "controls": results,
        "interpretation": (
            "Any accepted model is a false discovery of a hard two-regime "
            "mechanism for these data-generating processes. Wilson intervals "
            "describe task-level uncertainty for these two controls only."
        ),
        "limitations": [
            "Only two synthetic negative-control families.",
            "Finite task counts; intervals do not cover arbitrary distributions.",
            "No claim about latent or high-dimensional context.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=3)
    parser.add_argument("--seed", type=int, default=20261218)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.seed), indent=2))
