"""Predeclared null calibration for the G1 boundary-jump diagnostic.

The complete contextual candidate is selected on a training sample. The
boundary diagnostic is evaluated only on an independent validation sample.
Each null family is reported separately; no post-hoc mixture is used.
"""
from __future__ import annotations

import argparse
import json
from math import isfinite, sqrt
from pathlib import Path
from typing import Iterable

import numpy as np

from research.nra_event.contextual_discontinuity_diagnostic import diagnose_boundary_jump
from research.nra_event.contextual_sparse_affine import discover_contextual_sparse_affine_map

FAMILIES = (
    "smooth_nonlinear",
    "smooth_gradual_transition",
    "homoskedastic_sparse_affine",
    "heteroskedastic_context",
    "correlated_heteroskedastic_context",
    "heavy_tailed_sparse_affine",
    "high_dimensional_smooth_null",
)
BANDWIDTHS = (0.25, 0.35, 0.50)


def _sample(rng: np.random.Generator, family: str, n: int):
    dimensions = 12 if family == "high_dimensional_smooth_null" else 6
    x = rng.normal(size=(n, dimensions))
    if dimensions >= 6:
        x[:, 5] = 0.95 * x[:, 0] + sqrt(1.0 - 0.95**2) * x[:, 5]

    base = 0.8 + 1.1 * x[:, 1] - 0.6 * x[:, 3]
    if family == "smooth_nonlinear":
        mean = base + 0.45 * np.tanh(1.4 * x[:, 0])
        noise = np.full(n, 0.08)
    elif family == "smooth_gradual_transition":
        other = -0.5 - 0.9 * x[:, 2] + 0.7 * x[:, 4]
        weight = 0.5 * (1.0 + np.tanh(x[:, 0] / 0.4))
        mean = (1.0 - weight) * base + weight * other
        noise = np.full(n, 0.08)
    elif family == "homoskedastic_sparse_affine":
        mean = base
        noise = np.full(n, 0.08)
    elif family == "heteroskedastic_context":
        mean = base
        noise = np.where(x[:, 0] <= 0.0, 0.04, 0.32)
    elif family == "correlated_heteroskedastic_context":
        mean = base
        noise = np.where(x[:, 5] <= 0.0, 0.04, 0.32)
    elif family == "heavy_tailed_sparse_affine":
        mean = base
        noise = np.full(n, 0.08)
    elif family == "high_dimensional_smooth_null":
        mean = base + 0.35 * np.tanh(1.2 * x[:, 0]) + 0.15 * x[:, 7] ** 2
        noise = np.full(n, 0.08)
    else:
        raise ValueError(f"unknown null family: {family}")

    if family in {"heavy_tailed_sparse_affine"}:
        errors = rng.standard_t(df=3, size=n) / sqrt(3.0)
    else:
        errors = rng.normal(size=n)
    y = mean + noise * errors
    return x, y


def _wilson(successes: int, trials: int, z: float = 1.959963984540054):
    if trials == 0:
        return None
    p = successes / trials
    den = 1.0 + z * z / trials
    center = (p + z * z / (2.0 * trials)) / den
    margin = z * sqrt(p * (1.0 - p) / trials + z * z / (4.0 * trials * trials)) / den
    return [max(0.0, center - margin), min(1.0, center + margin)]


def run_calibration(
    tasks_per_family: int = 10_000,
    train_size: int = 500,
    validation_size: int = 4_000,
    seed: int = 20261223,
    families: Iterable[str] = FAMILIES,
    bandwidths: Iterable[float] = BANDWIDTHS,
) -> dict:
    families = tuple(families)
    bandwidths = tuple(float(value) for value in bandwidths)
    if tasks_per_family < 1 or train_size < 100 or validation_size < 200:
        raise ValueError("tasks must be positive, train_size >=100, validation_size >=200")
    if not families or any(family not in FAMILIES for family in families):
        raise ValueError("families must be a non-empty subset of the predeclared null families")
    if not bandwidths or any(not isfinite(value) or value <= 0 for value in bandwidths):
        raise ValueError("bandwidths must be finite, positive, and non-empty")

    target_familywise_alpha = 0.01
    corrected_per_bandwidth_alpha = target_familywise_alpha / len(bandwidths)
    family_results = []
    for family_index, family in enumerate(families):
        counts = {
            bandwidth: {"accepted": 0, "corrected_accepted": 0, "available": 0}
            for bandwidth in bandwidths
        }
        candidate_count = 0
        diagnostic_available_any = 0
        any_bandwidth_false_accepts = 0
        any_bandwidth_corrected_false_accepts = 0
        for task_index in range(tasks_per_family):
            task_seed = seed + family_index * 1_000_003 + task_index
            rng = np.random.default_rng(task_seed)
            x_train, y_train = _sample(rng, family, train_size)
            x_validation, y_validation = _sample(rng, family, validation_size)
            pairs = [(row, (float(value),)) for row, value in zip(x_train, y_train)]
            candidate = discover_contextual_sparse_affine_map(
                pairs, max_features=2, minimum_improvement_bic=6.0
            )
            if candidate is None:
                continue
            candidate_count += 1
            any_available = False
            any_accepted = False
            any_corrected_accepted = False
            for bandwidth in bandwidths:
                result = diagnose_boundary_jump(
                    x_validation,
                    y_validation,
                    gate_feature=int(candidate.context_feature),
                    threshold=float(candidate.threshold),
                    bandwidth=bandwidth,
                    alpha=0.05,
                    minimum_region_samples=40,
                )
                if result.get("available"):
                    any_available = True
                    counts[bandwidth]["available"] += 1
                    counts[bandwidth]["accepted"] += int(result["accepted"])
                    corrected_accepted = result["p_value"] < corrected_per_bandwidth_alpha
                    counts[bandwidth]["corrected_accepted"] += int(corrected_accepted)
                    any_accepted = any_accepted or bool(result["accepted"])
                    any_corrected_accepted = any_corrected_accepted or corrected_accepted
            diagnostic_available_any += int(any_available)
            any_bandwidth_false_accepts += int(any_accepted)
            any_bandwidth_corrected_false_accepts += int(any_corrected_accepted)

        per_bandwidth = {}
        for bandwidth, values in counts.items():
            available = values["available"]
            accepted = values["accepted"]
            per_bandwidth[str(bandwidth)] = {
                "false_accepts": accepted,
                "corrected_false_accepts": values["corrected_accepted"],
                "corrected_per_bandwidth_alpha": corrected_per_bandwidth_alpha,
                "corrected_false_acceptance_rate_all_tasks": values["corrected_accepted"] / tasks_per_family,
                "corrected_wilson_95_all_tasks": _wilson(values["corrected_accepted"], tasks_per_family),
                "all_null_tasks": tasks_per_family,
                "false_acceptance_rate_all_tasks": accepted / tasks_per_family,
                "wilson_95_all_tasks": _wilson(accepted, tasks_per_family),
                "diagnostic_available_tasks": available,
                "false_acceptance_rate_when_available": (
                    accepted / available if available else None
                ),
                "wilson_95_when_available": _wilson(accepted, available),
                "abstentions_or_no_candidate": tasks_per_family - available,
            }
        family_results.append({
            "family": family,
            "tasks": tasks_per_family,
            "candidate_discovery_count": candidate_count,
            "candidate_discovery_rate": candidate_count / tasks_per_family,
            "diagnostic_available_any_bandwidth": diagnostic_available_any,
            "any_bandwidth_false_accepts": any_bandwidth_false_accepts,
            "any_bandwidth_false_acceptance_rate_all_tasks": any_bandwidth_false_accepts / tasks_per_family,
            "any_bandwidth_false_acceptance_wilson_95": _wilson(any_bandwidth_false_accepts, tasks_per_family),
            "any_bandwidth_corrected_false_accepts": any_bandwidth_corrected_false_accepts,
            "any_bandwidth_corrected_false_acceptance_rate_all_tasks": any_bandwidth_corrected_false_accepts / tasks_per_family,
            "any_bandwidth_corrected_false_acceptance_wilson_95": _wilson(any_bandwidth_corrected_false_accepts, tasks_per_family),
            "per_bandwidth": per_bandwidth,
            "predeclared_null": True,
            "interpretation": "Any accepted boundary jump is a false positive for this no-hard-mean-switch generator.",
        })

    return {
        "seed": seed,
        "tasks_per_family": tasks_per_family,
        "train_size": train_size,
        "independent_validation_size": validation_size,
        "bandwidths": list(bandwidths),
        "alpha": 0.05,
        "target_familywise_alpha": target_familywise_alpha,
        "bonferroni_per_bandwidth_alpha": corrected_per_bandwidth_alpha,
        "families": family_results,
        "selection_protocol": "candidate and threshold selected on training only; boundary diagnostic uses independently generated validation data",
        "null_families": list(families),
        "acceptance_floor_reference": "G1 false discovery target <=1%; report each null family separately and do not pool",
        "limitations": [
            "Synthetic predeclared null families only; not a distribution-free guarantee.",
            "Wilson intervals are task-level binomial intervals.",
            "Candidate discovery abstentions are counted in the all-task denominator.",
            "Bandwidth results are correlated within each task; do not treat them as independent replications.",
            "Bonferroni counts are a conservative multiplicity sensitivity analysis only; uncalibrated p-values do not guarantee the nominal family-wise bound.",
            "This calibration does not test true-switch sensitivity or establish G1 passage.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks-per-family", type=int, default=10_000)
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--validation-size", type=int, default=4_000)
    parser.add_argument("--seed", type=int, default=20261223)
    parser.add_argument("--families", nargs="+", default=list(FAMILIES))
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    payload = json.dumps(run_calibration(
        tasks_per_family=args.tasks_per_family,
        train_size=args.train_size,
        validation_size=args.validation_size,
        seed=args.seed,
        families=args.families,
    ), indent=2)
    if args.output:
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
