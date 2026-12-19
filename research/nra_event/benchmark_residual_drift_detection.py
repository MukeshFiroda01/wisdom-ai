"""Evaluate residual-based detection of target-mechanism drift.

A model is fit only on training data. A separate labelled calibration batch is
then used to test whether its residual error has changed. The calibration batch
is not used to refit the model. This is a simple statistical control, not an
NRA-specific algorithm or proof of general drift detection.
"""
from __future__ import annotations

import argparse
import json
from math import sqrt
from statistics import mean

import numpy as np

from research.nra_event.benchmark_sparse_affine_distribution_shift import (
    _features,
    _target,
)
from research.nra_event.noisy_sparse_affine_discovery import (
    discover_noisy_sparse_affine_map,
)


def _wilson(successes: int, total: int) -> list[float] | None:
    if total == 0:
        return None
    z = 1.959963984540054
    p = successes / total
    den = 1.0 + z * z / total
    center = (p + z * z / (2.0 * total)) / den
    radius = z * sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total)) / den
    return [max(0.0, center - radius), min(1.0, center + radius)]


def run(
    seeds: list[int],
    tasks_per_seed: int = 30,
    train_examples: int = 180,
    calibration_sizes: list[int] | None = None,
    noise: float = 0.2,
    z_threshold: float = 1.645,
    empirical_blocks: int = 200,
) -> dict:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be nonempty and unique")
    if tasks_per_seed < 1 or train_examples < 10 or noise <= 0:
        raise ValueError("invalid task count, training size, or noise")
    sizes = calibration_sizes or [10, 20, 50, 100]
    if any(n < 2 for n in sizes):
        raise ValueError("calibration sizes must be at least 2")
    if empirical_blocks < 20:
        raise ValueError("empirical_blocks must be at least 20")

    # Drift strengths interpolate between the training target and a distinct
    # target mechanism. Noise inflation is a negative control: it worsens
    # residuals without changing the conditional mean mechanism.
    conditions = (
        ("stable", 0.0, 0.0, 1.0),
        ("covariate_shift_only", -0.99, 0.0, 1.0),
        ("outcome_noise_increase", 0.0, 0.0, 3.0),
        ("mechanism_drift_weak", 0.0, 0.10, 1.0),
        ("mechanism_drift_moderate", 0.0, 0.25, 1.0),
        ("mechanism_drift_strong", 0.0, 0.50, 1.0),
        ("mechanism_drift_large", 0.0, 1.00, 1.0),
    )
    rows = []
    for n_cal in sizes:
        for condition, calibration_corr, drift_strength, outcome_noise_scale in conditions:
            detected = false_alarms = misses = accepted = 0
            empirical_detected = empirical_false_alarms = empirical_misses = 0
            calibration_mses = []
            for seed in seeds:
                rng = np.random.default_rng(seed)
                for _ in range(tasks_per_seed):
                    train_x = _features(rng, train_examples, 0.0)
                    train_y = _target(train_x, noise, rng)
                    examples = [(x, (float(y),)) for x, y in zip(train_x, train_y)]
                    model = discover_noisy_sparse_affine_map(
                        examples, max_features=2, ambiguity_delta_bic=2.0
                    )
                    if model is None:
                        continue
                    train_pred = np.asarray([model.apply(x)[0] for x in train_x])
                    train_mse = float(np.mean((train_pred - train_y) ** 2))
                    # Account approximately for uncertainty in both variance
                    # estimates; threshold is fixed before calibration labels.
                    p = len(model.outputs[0].features) + 1
                    residual_dof = max(1, train_examples - p)
                    # Correct the in-sample residual variance's downward bias.
                    train_variance = train_mse * train_examples / residual_dof
                    relative_se = sqrt(2.0 / n_cal + 2.0 / residual_dof)
                    gaussian_threshold = train_variance * (1.0 + z_threshold * relative_se)

                    # Independent in-distribution reference blocks; monitoring
                    # examples are not used to set this empirical threshold.
                    reference_mses = []
                    for _ in range(empirical_blocks):
                        ref_x = _features(rng, n_cal, 0.0)
                        ref_y = _target(ref_x, noise, rng)
                        ref_pred = np.asarray([model.apply(x)[0] for x in ref_x])
                        reference_mses.append(float(np.mean((ref_pred - ref_y) ** 2)))
                    empirical_threshold = float(np.quantile(reference_mses, 0.95))

                    cal_x = _features(rng, n_cal, calibration_corr)
                    if drift_strength > 0.0:
                        original_mean = 0.8 + 1.7 * cal_x[:, 1] - 0.4 * cal_x[:, 5]
                        changed_mean = 0.8 - 1.2 * cal_x[:, 2] + 0.9 * cal_x[:, 5]
                        cal_mean = (
                            (1.0 - drift_strength) * original_mean
                            + drift_strength * changed_mean
                        )
                        cal_y = cal_mean + rng.normal(
                            scale=noise * outcome_noise_scale, size=n_cal
                        )
                    else:
                        cal_y = _target(cal_x, noise * outcome_noise_scale, rng)
                    cal_pred = np.asarray([model.apply(x)[0] for x in cal_x])
                    cal_mse = float(np.mean((cal_pred - cal_y) ** 2))
                    alarm = cal_mse > gaussian_threshold
                    empirical_alarm = cal_mse > empirical_threshold
                    accepted += 1
                    empirical_detected += int(empirical_alarm)
                    detected += int(alarm)
                    calibration_mses.append(cal_mse)
                    if drift_strength == 0.0:
                        false_alarms += int(alarm)
                        empirical_false_alarms += int(empirical_alarm)
                    else:
                        misses += int(not alarm)
                        empirical_misses += int(not empirical_alarm)

            rows.append({
                "detector": "gaussian_variance_approximation",
                "condition": condition,
                "mechanism_drift_strength": drift_strength,
                "outcome_noise_scale": outcome_noise_scale,
                "calibration_size": n_cal,
                "tasks": accepted,
                "alarms": detected,
                "alarm_rate": detected / accepted if accepted else None,
                "wilson_95": _wilson(detected, accepted),
                "false_alarms": false_alarms,
                "false_alarm_rate": (
                    false_alarms / accepted if accepted and drift_strength == 0.0 else None
                ),
                "detection_rate": (
                    detected / accepted if accepted and drift_strength > 0.0 else None
                ),
                "misses": misses,
                "mean_calibration_mse": mean(calibration_mses) if calibration_mses else None,
                "threshold_z": z_threshold,
            })
            rows.append({
                "detector": "independent_empirical_95th_percentile",
                "condition": condition,
                "mechanism_drift_strength": drift_strength,
                "outcome_noise_scale": outcome_noise_scale,
                "calibration_size": n_cal,
                "tasks": accepted,
                "alarms": empirical_detected,
                "alarm_rate": empirical_detected / accepted if accepted else None,
                "wilson_95": _wilson(empirical_detected, accepted),
                "false_alarms": empirical_false_alarms,
                "false_alarm_rate": (
                    empirical_false_alarms / accepted
                    if accepted and drift_strength == 0.0 else None
                ),
                "detection_rate": (
                    empirical_detected / accepted
                    if accepted and drift_strength > 0.0 else None
                ),
                "misses": empirical_misses,
                "mean_calibration_mse": mean(calibration_mses) if calibration_mses else None,
                "reference_blocks": empirical_blocks,
                "reference_quantile": 0.95,
            })
    return {
        "seeds": seeds,
        "tasks_per_seed": tasks_per_seed,
        "train_examples": train_examples,
        "noise_std": noise,
        "calibration_sizes": sizes,
        "methods": ["Gaussian variance approximation", "independent empirical 95th-percentile reference-block threshold"],
        "empirical_reference_blocks": empirical_blocks,
        "results": rows,
        "limitations": [
            "Synthetic linear mechanisms only.",
            "Uses labelled post-training calibration examples; no zero-shot drift detection.",
            "Residual alarms cannot distinguish mechanism changes from increased outcome noise.",
            "Empirical threshold depends on reference blocks representing the no-drift distribution.",
            "Does not adapt or repair the model after detecting drift.",
            "Conventional residual monitoring, not a novel NRA method.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--tasks", type=int, default=30)
    parser.add_argument("--train-examples", type=int, default=180)
    parser.add_argument("--calibration-sizes", type=int, nargs="+", default=[10, 20, 50, 100])
    parser.add_argument("--noise", type=float, default=0.2)
    parser.add_argument("--empirical-blocks", type=int, default=200)
    parser.add_argument("--output")
    args = parser.parse_args()
    result = run(args.seeds, args.tasks, args.train_examples, args.calibration_sizes, args.noise, empirical_blocks=args.empirical_blocks)
    rendered = json.dumps(result, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(rendered + "\\n")
    print(rendered)
