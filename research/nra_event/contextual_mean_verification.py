"""Independent verification of a context-gated conditional-mean change.

The candidate feature and threshold must be selected before this function is
called. This verifier uses untouched observations and tests whether residual
location from a global affine baseline differs across the proposed regions.
It is deliberately separate from predictive-loss and variance diagnostics.
"""
from __future__ import annotations

from math import erfc, isfinite, sqrt
from typing import Sequence

import numpy as np


def verify_contextual_mean_change(
    global_model,
    candidate,
    x_validation: Sequence[Sequence[float]],
    y_validation: Sequence[float],
    *,
    alpha: float = 0.05,
    minimum_region_samples: int = 20,
) -> dict[str, float | int | bool | None]:
    """Test held-out residual-mean difference across a preselected context split.

    Uses a two-sided Welch-style standard error, which does not pool the
    region variances. The normal-reference p-value is an approximation; this
    is a diagnostic verifier, not a distribution-free guarantee.
    """
    if not 0.0 < alpha < 1.0 or minimum_region_samples < 2:
        raise ValueError("alpha must be in (0, 1) and minimum_region_samples >= 2")
    try:
        x = np.asarray(x_validation, dtype=float)
        y = np.asarray(y_validation, dtype=float)
        feature = int(candidate.context_feature)
        threshold = float(candidate.threshold)
    except (TypeError, ValueError, AttributeError):
        return {"accepted": False, "p_value": None, "reason": "invalid_input"}
    if x.ndim != 2 or y.ndim != 1 or x.shape[0] != y.shape[0]:
        return {"accepted": False, "p_value": None, "reason": "shape_mismatch"}
    if feature < 0 or feature >= x.shape[1] or not np.isfinite(x).all() or not np.isfinite(y).all():
        return {"accepted": False, "p_value": None, "reason": "non_finite_or_invalid_feature"}

    try:
        baseline = np.asarray([global_model.apply(row)[0] for row in x], dtype=float)
    except (TypeError, ValueError, IndexError):
        return {"accepted": False, "p_value": None, "reason": "prediction_failed"}
    if baseline.shape != y.shape or not np.isfinite(baseline).all():
        return {"accepted": False, "p_value": None, "reason": "invalid_predictions"}

    lower_mask = x[:, feature] <= threshold
    lower = y[lower_mask] - baseline[lower_mask]
    upper = y[~lower_mask] - baseline[~lower_mask]
    n_lower, n_upper = len(lower), len(upper)
    if min(n_lower, n_upper) < minimum_region_samples:
        return {
            "accepted": False, "p_value": None, "reason": "insufficient_region_samples",
            "n_lower": n_lower, "n_upper": n_upper,
        }

    mean_difference = float(np.mean(lower) - np.mean(upper))
    var_lower = float(np.var(lower, ddof=1))
    var_upper = float(np.var(upper, ddof=1))
    standard_error = sqrt(var_lower / n_lower + var_upper / n_upper)
    if standard_error == 0.0:
        p_value = 0.0 if mean_difference != 0.0 else 1.0
        statistic = float("inf") if mean_difference != 0.0 else 0.0
    else:
        statistic = mean_difference / standard_error
        p_value = erfc(abs(statistic) / sqrt(2.0))
    variance_ratio = (
        max(var_lower, var_upper) / min(var_lower, var_upper)
        if min(var_lower, var_upper) > 0.0 else float("inf")
    )
    return {
        "accepted": bool(p_value < alpha),
        "p_value": float(p_value),
        "statistic": float(statistic),
        "mean_residual_difference": mean_difference,
        "standard_error": float(standard_error),
        "lower_residual_variance": var_lower,
        "upper_residual_variance": var_upper,
        "residual_variance_ratio": float(variance_ratio),
        "n_lower": n_lower,
        "n_upper": n_upper,
        "alpha": float(alpha),
        "reason": "mean_difference_detected" if p_value < alpha else "no_mean_difference_detected",
    }
