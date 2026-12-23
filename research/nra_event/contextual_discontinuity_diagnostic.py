"""Diagnostic for a discontinuous conditional-mean jump at a preselected gate.

This is an experimental diagnostic, not a calibrated G1 acceptance test.
It estimates the two one-sided boundary limits using local quadratic
regressions with HC3 heteroskedasticity-robust covariance.
"""
from __future__ import annotations

from math import isfinite, sqrt
from numbers import Real
from typing import Sequence

import numpy as np

from research.nra_event.contextual_mean_verification import (
    _student_t_two_sided_p,
)


def _local_boundary_fit(
    x: np.ndarray,
    y: np.ndarray,
    *,
    gate_feature: int,
    threshold: float,
    reference: np.ndarray,
    bandwidth: float,
) -> tuple[float, float, int] | None:
    dx = x[:, gate_feature] - threshold
    other = np.delete(x, gate_feature, axis=1)
    centered_other = other - reference
    design = np.column_stack((np.ones(len(x)), dx, dx * dx, centered_other))
    if len(x) <= design.shape[1] or np.linalg.matrix_rank(design) < design.shape[1]:
        return None
    try:
        coefficients, _, _, _ = np.linalg.lstsq(design, y, rcond=None)
        residual = y - design @ coefficients
        gram_inverse = np.linalg.inv(design.T @ design)
        leverage = np.einsum("ij,jk,ik->i", design, gram_inverse, design)
        if np.any(leverage >= 1.0):
            return None
        adjusted = residual / (1.0 - leverage)
        meat = design.T @ (design * (adjusted * adjusted)[:, None])
        covariance = gram_inverse @ meat @ gram_inverse
        variance_at_boundary = float(covariance[0, 0])
    except np.linalg.LinAlgError:
        return None
    estimate = float(coefficients[0])
    if not isfinite(estimate) or not isfinite(variance_at_boundary) or variance_at_boundary <= 0:
        return None
    return estimate, variance_at_boundary, len(x)


def diagnose_boundary_jump(
    x_validation: Sequence[Sequence[float]],
    y_validation: Sequence[float],
    *,
    gate_feature: int,
    threshold: float,
    bandwidth: float = 0.35,
    alpha: float = 0.05,
    minimum_region_samples: int = 40,
) -> dict:
    """Estimate the conditional-mean jump at a training-selected threshold.

    A separate local quadratic is fitted on either side. The gate coordinate
    and its square are included, so a smooth local trend is not mistaken for
    a level jump as readily as with a residual-mean comparison.
    """
    if (
        isinstance(alpha, bool) or not isinstance(alpha, Real)
        or not isfinite(float(alpha)) or not 0.0 < float(alpha) < 1.0
        or isinstance(threshold, bool) or not isinstance(threshold, Real)
        or not isfinite(float(threshold))
        or isinstance(bandwidth, bool) or not isinstance(bandwidth, Real)
        or not isfinite(float(bandwidth)) or float(bandwidth) <= 0.0
        or isinstance(minimum_region_samples, bool)
        or not isinstance(minimum_region_samples, int)
        or minimum_region_samples < 4
        or isinstance(gate_feature, bool)
        or not isinstance(gate_feature, int)
    ):
        raise ValueError("alpha and bandwidth must be finite real numbers; gate_feature and minimum_region_samples must be integers; alpha must be in (0,1), bandwidth >0, and minimum_region_samples >=4")
    alpha = float(alpha)
    threshold = float(threshold)
    bandwidth = float(bandwidth)
    try:
        x_array = np.asarray(x_validation, dtype=float)
        y_array = np.asarray(y_validation, dtype=float)
        feature_value = float(gate_feature)
        if not isfinite(feature_value) or not feature_value.is_integer():
            raise ValueError
        feature = int(feature_value)
    except (TypeError, ValueError, OverflowError):
        return {"available": False, "reason": "invalid_input", "calibrated": False}
    if (
        x_array.ndim != 2 or y_array.ndim != 1
        or len(x_array) != len(y_array)
        or feature < 0 or feature >= x_array.shape[1]
        or not np.isfinite(x_array).all() or not np.isfinite(y_array).all()
        or not isfinite(threshold) or not isfinite(bandwidth)
    ):
        return {"available": False, "reason": "invalid_input", "calibrated": False}

    gate = x_array[:, feature]
    lower_mask = (gate >= threshold - bandwidth) & (gate < threshold)
    upper_mask = (gate >= threshold) & (gate <= threshold + bandwidth)
    x_lower, y_lower = x_array[lower_mask], y_array[lower_mask]
    x_upper, y_upper = x_array[upper_mask], y_array[upper_mask]
    n_lower, n_upper = len(y_lower), len(y_upper)
    if min(n_lower, n_upper) < minimum_region_samples:
        return {
            "available": False, "reason": "insufficient_local_samples",
            "n_lower": n_lower, "n_upper": n_upper, "calibrated": False,
        }

    reference = np.mean(
        np.delete(np.vstack((x_lower, x_upper)), feature, axis=1), axis=0
    )
    left = _local_boundary_fit(
        x_lower, y_lower, gate_feature=feature, threshold=threshold,
        reference=reference, bandwidth=bandwidth,
    )
    right = _local_boundary_fit(
        x_upper, y_upper, gate_feature=feature, threshold=threshold,
        reference=reference, bandwidth=bandwidth,
    )
    if left is None or right is None:
        return {
            "available": False, "reason": "local_fit_underdetermined",
            "n_lower": n_lower, "n_upper": n_upper, "calibrated": False,
        }

    left_limit, left_variance, _ = left
    right_limit, right_variance, _ = right
    jump = left_limit - right_limit
    standard_error = sqrt(left_variance + right_variance)
    if not isfinite(standard_error) or standard_error <= 0:
        return {
            "available": False, "reason": "invalid_standard_error",
            "n_lower": n_lower, "n_upper": n_upper, "calibrated": False,
        }
    statistic = jump / standard_error
    degrees_of_freedom = float(min(n_lower, n_upper) - (x_array.shape[1] + 2))
    if degrees_of_freedom <= 0:
        return {
            "available": False, "reason": "insufficient_degrees_of_freedom",
            "n_lower": n_lower, "n_upper": n_upper, "calibrated": False,
        }
    p_value = _student_t_two_sided_p(statistic, degrees_of_freedom)
    return {
        "available": True,
        "accepted": bool(p_value < alpha),
        "jump_left_minus_right": float(jump),
        "standard_error_hc3": float(standard_error),
        "statistic": float(statistic),
        "degrees_of_freedom": degrees_of_freedom,
        "p_value": float(p_value),
        "alpha": float(alpha),
        "bandwidth": float(bandwidth),
        "n_lower": n_lower,
        "n_upper": n_upper,
        "left_boundary_limit": float(left_limit),
        "right_boundary_limit": float(right_limit),
        "calibrated": False,
        "reason": "boundary_jump_detected" if p_value < alpha else "no_boundary_jump_detected",
        "warning": (
            "Diagnostic only: empirical type-I error, bandwidth sensitivity, "
            "and selection effects have not yet been calibrated."
        ),
    }
