"""Ground-truth mechanism-recovery audit for the predeclared G1 true-switch generator.

This measures recovery of the generating context, threshold, supports and
coefficients. Verifier significance is deliberately not used as a substitute.
"""
from __future__ import annotations

import argparse
import json
from math import isfinite
from pathlib import Path

import numpy as np

from research.nra_event.benchmark_contextual_alternative_nulls import _sample
from research.nra_event.contextual_sparse_affine import (
    _discover_contextual_sparse_affine_map_with_global_model,
)

SEEDS = (20261231, *range(20270101, 20270130))
TASKS_PER_SEED = 20
TRAIN_SIZE = 500
VALIDATION_SIZE = 2000
THRESHOLD_ABS_TOLERANCE = 0.10
COEFFICIENT_ABS_TOLERANCE = 0.15
EXPECTED = {
    "context_feature": 0,
    "threshold": 0.0,
    "lower_support": (1, 3),
    "upper_support": (2, 4),
    "lower_coefficients": (1.2, 2.0, -0.5),
    "upper_coefficients": (-0.7, -1.5, 0.8),
}


def _rule_recovery(rule, support, coefficients):
    support_ok = tuple(rule.features) == support
    actual = np.asarray(rule.coefficients, dtype=np.float64)
    target = np.asarray(coefficients, dtype=np.float64)
    coefficient_errors = np.abs(actual - target) if actual.shape == target.shape else np.asarray([float("inf")])
    coefficient_ok = (
        actual.shape == target.shape
        and bool(np.isfinite(actual).all())
        and bool((coefficient_errors <= COEFFICIENT_ABS_TOLERANCE).all())
    )
    return {
        "support_exact": support_ok,
        "coefficients_within_absolute_tolerance": coefficient_ok,
        "max_absolute_coefficient_error": (
            float(coefficient_errors.max()) if np.isfinite(coefficient_errors).all() else None
        ),
    }


def mechanism_recovery(candidate) -> dict:
    if candidate is None:
        return {
            "candidate_present": False,
            "context_feature_exact": False,
            "threshold_within_absolute_tolerance": False,
            "lower_support_exact": False,
            "upper_support_exact": False,
            "lower_coefficients_within_tolerance": False,
            "upper_coefficients_within_tolerance": False,
            "exact_mechanism_recovered": False,
            "threshold_absolute_error": None,
            "lower_max_absolute_coefficient_error": None,
            "upper_max_absolute_coefficient_error": None,
        }
    if len(candidate.lower.outputs) != 1 or len(candidate.upper.outputs) != 1:
        raise ValueError("ground-truth audit expects exactly one output rule per region")
    lower = _rule_recovery(candidate.lower.outputs[0], EXPECTED["lower_support"], EXPECTED["lower_coefficients"])
    upper = _rule_recovery(candidate.upper.outputs[0], EXPECTED["upper_support"], EXPECTED["upper_coefficients"])
    threshold_error = abs(float(candidate.threshold) - EXPECTED["threshold"])
    context_ok = candidate.context_feature == EXPECTED["context_feature"]
    threshold_ok = isfinite(threshold_error) and threshold_error <= THRESHOLD_ABS_TOLERANCE
    exact = (
        context_ok and threshold_ok and lower["support_exact"] and upper["support_exact"]
        and lower["coefficients_within_absolute_tolerance"]
        and upper["coefficients_within_absolute_tolerance"]
    )
    return {
        "candidate_present": True,
        "context_feature_exact": context_ok,
        "threshold_within_absolute_tolerance": threshold_ok,
        "lower_support_exact": lower["support_exact"],
        "upper_support_exact": upper["support_exact"],
        "lower_coefficients_within_tolerance": lower["coefficients_within_absolute_tolerance"],
        "upper_coefficients_within_tolerance": upper["coefficients_within_absolute_tolerance"],
        "exact_mechanism_recovered": exact,
        "threshold_absolute_error": threshold_error,
        "lower_max_absolute_coefficient_error": lower["max_absolute_coefficient_error"],
        "upper_max_absolute_coefficient_error": upper["max_absolute_coefficient_error"],
    }


def run(seed: int, tasks: int = TASKS_PER_SEED, train_size: int = TRAIN_SIZE) -> dict:
    if seed not in SEEDS or tasks < 1 or train_size < 60:
        raise ValueError("seed must be predeclared; tasks must be positive; train_size >= 60")
    rng = np.random.default_rng(seed)
    fields = (
        "candidate_present", "context_feature_exact", "threshold_within_absolute_tolerance",
        "lower_support_exact", "upper_support_exact",
        "lower_coefficients_within_tolerance", "upper_coefficients_within_tolerance",
        "exact_mechanism_recovered",
    )
    counts = {field: 0 for field in fields}
    abstention_reasons = {}
    for _ in range(tasks):
        x, y = _sample(rng, "true_switch", train_size, 0.04)
        examples = [(row, (float(target),)) for row, target in zip(x, y)]
        candidate, reason, _global = _discover_contextual_sparse_affine_map_with_global_model(
            examples, max_features=2, minimum_improvement_bic=6.0
        )
        if candidate is None:
            abstention_reasons[reason] = abstention_reasons.get(reason, 0) + 1
        result = mechanism_recovery(candidate)
        for field in fields:
            counts[field] += int(result[field])
    return {
        "protocol": {
            "seed": seed,
            "tasks_requested": tasks,
            "train_size": train_size,
            "generator": "benchmark_contextual_alternative_nulls._sample(true_switch)",
            "noise_scale": 0.04,
            "max_features": 2,
            "minimum_improvement_bic": 6.0,
            "expected_context_feature": EXPECTED["context_feature"],
            "expected_threshold": EXPECTED["threshold"],
            "expected_lower_support": list(EXPECTED["lower_support"]),
            "expected_upper_support": list(EXPECTED["upper_support"]),
            "expected_lower_coefficients": list(EXPECTED["lower_coefficients"]),
            "expected_upper_coefficients": list(EXPECTED["upper_coefficients"]),
            "threshold_absolute_tolerance": THRESHOLD_ABS_TOLERANCE,
            "coefficient_absolute_tolerance": COEFFICIENT_ABS_TOLERANCE,
            "exact_recovery_requires_all_components": True,
            "acceptance_floor_unchanged": 0.99,
        },
        "counts": counts,
        "rates_among_all_requested": {field: counts[field] / tasks for field in fields},
        "abstention_reasons": abstention_reasons,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--tasks", type=int, default=TASKS_PER_SEED)
    parser.add_argument("--train-size", type=int, default=TRAIN_SIZE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.seed, args.tasks, args.train_size)
    rendered = json.dumps(result, indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
