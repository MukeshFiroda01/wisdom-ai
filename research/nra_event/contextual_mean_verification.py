"""Independent verification of a context-gated conditional-mean change.

The candidate feature and threshold must be selected before this function is
called. This verifier uses untouched observations and tests whether residual
location from a global affine baseline differs across the proposed regions.
It uses a Welch-Satterthwaite degrees-of-freedom correction, avoiding the
normal-reference approximation used by the earlier verifier.
"""
from __future__ import annotations

from math import exp, isfinite, isnan, lgamma, log, log1p, sqrt
from typing import Sequence

import numpy as np


def _beta_continued_fraction(a: float, b: float, x: float) -> float:
    """Evaluate the incomplete-beta continued fraction (Numerical Recipes)."""
    max_iterations = 200
    epsilon = 3.0e-14
    floor = 1.0e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < floor:
        d = floor
    d = 1.0 / d
    result = d
    for iteration in range(1, max_iterations + 1):
        twice = 2 * iteration
        coefficient = (
            iteration * (b - iteration) * x
            / ((qam + twice) * (a + twice))
        )
        d = 1.0 + coefficient * d
        if abs(d) < floor:
            d = floor
        c = 1.0 + coefficient / c
        if abs(c) < floor:
            c = floor
        d = 1.0 / d
        result *= d * c

        coefficient = (
            -(a + iteration) * (qab + iteration) * x
            / ((a + twice) * (qap + twice))
        )
        d = 1.0 + coefficient * d
        if abs(d) < floor:
            d = floor
        c = 1.0 + coefficient / c
        if abs(c) < floor:
            c = floor
        d = 1.0 / d
        delta = d * c
        result *= delta
        if abs(delta - 1.0) < epsilon:
            return result
    raise ArithmeticError("incomplete-beta continued fraction did not converge")


def _regularized_incomplete_beta(a: float, b: float, x: float) -> float:
    if a <= 0.0 or b <= 0.0 or not 0.0 <= x <= 1.0:
        raise ValueError("invalid incomplete-beta arguments")
    if x == 0.0:
        return 0.0
    if x == 1.0:
        return 1.0
    log_beta_factor = (
        lgamma(a + b) - lgamma(a) - lgamma(b)
        + a * log(x) + b * log1p(-x)
    )
    beta_factor = exp(log_beta_factor)
    if x < (a + 1.0) / (a + b + 2.0):
        return beta_factor * _beta_continued_fraction(a, b, x) / a
    return 1.0 - beta_factor * _beta_continued_fraction(b, a, 1.0 - x) / b


def _student_t_two_sided_p(statistic: float, degrees_of_freedom: float) -> float:
    if degrees_of_freedom <= 0.0 or not isfinite(degrees_of_freedom):
        raise ValueError("degrees of freedom must be finite and positive")
    if statistic == 0.0:
        return 1.0
    if isnan(statistic):
        raise ValueError("t statistic must not be NaN")
    if not isfinite(statistic):
        return 0.0
    x = degrees_of_freedom / (degrees_of_freedom + statistic * statistic)
    return min(1.0, max(0.0, _regularized_incomplete_beta(
        degrees_of_freedom / 2.0, 0.5, x
    )))


def verify_contextual_mean_change(
    global_model,
    candidate,
    x_validation: Sequence[Sequence[float]],
    y_validation: Sequence[float],
    *,
    alpha: float = 0.05,
    minimum_region_samples: int = 20,
) -> dict[str, float | int | bool | str | None]:
    """Test held-out residual-mean difference across a preselected context split.

    The candidate feature and threshold must be fixed using training data only.
    Validation residuals are tested with a two-sided Welch t statistic and
    Welch-Satterthwaite degrees of freedom. This is still a model-based test,
    not a distribution-free guarantee or a correction for testing multiple
    validation candidates.
    """
    try:
        alpha_valid = (
            not isinstance(alpha, bool)
            and isfinite(alpha)
            and 0.0 < alpha < 1.0
        )
    except (TypeError, ValueError, OverflowError):
        alpha_valid = False
    if (
        not alpha_valid
        or isinstance(minimum_region_samples, bool)
        or not isinstance(minimum_region_samples, int)
        or minimum_region_samples < 2
    ):
        raise ValueError("alpha must be in (0, 1) and minimum_region_samples must be an integer >= 2")
    try:
        x = np.asarray(x_validation, dtype=float)
        y = np.asarray(y_validation, dtype=float)
        feature_value = float(candidate.context_feature)
        threshold = float(candidate.threshold)
        if (
            isinstance(candidate.context_feature, bool)
            or isinstance(candidate.threshold, bool)
            or not isfinite(feature_value)
            or not feature_value.is_integer()
            or not isfinite(threshold)
        ):
            return {"accepted": False, "p_value": None, "reason": "invalid_input"}
        feature = int(feature_value)
    except (TypeError, ValueError, AttributeError, OverflowError):
        return {"accepted": False, "p_value": None, "reason": "invalid_input"}
    if x.ndim != 2 or y.ndim != 1 or x.shape[0] != y.shape[0]:
        return {"accepted": False, "p_value": None, "reason": "shape_mismatch"}
    if feature < 0 or feature >= x.shape[1] or not np.isfinite(x).all() or not np.isfinite(y).all():
        return {"accepted": False, "p_value": None, "reason": "non_finite_or_invalid_feature"}

    try:
        baseline = np.asarray([global_model.apply(row)[0] for row in x], dtype=float)
    except (TypeError, ValueError, IndexError, AttributeError, OverflowError, FloatingPointError):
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

    # Finite inputs can still overflow during subtraction, squaring, or
    # variance aggregation. Treat these as unavailable evidence, never as a
    # significant result.
    if not np.isfinite(lower).all() or not np.isfinite(upper).all():
        return {"accepted": False, "p_value": None, "reason": "numerical_overflow"}
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        mean_difference = float(np.mean(lower) - np.mean(upper))
        var_lower = float(np.var(lower, ddof=1))
        var_upper = float(np.var(upper, ddof=1))
        lower_component = var_lower / n_lower
        upper_component = var_upper / n_upper
        variance_sum = lower_component + upper_component
        standard_error = sqrt(variance_sum) if variance_sum >= 0.0 else float("nan")
        component_scale = max(lower_component, upper_component)
        if component_scale > 0.0 and isfinite(component_scale):
            scaled_lower = lower_component / component_scale
            scaled_upper = upper_component / component_scale
            denominator = (
                scaled_lower * scaled_lower / (n_lower - 1)
                + scaled_upper * scaled_upper / (n_upper - 1)
            )
        else:
            scaled_lower = 0.0
            scaled_upper = 0.0
            denominator = 0.0
    if not all(isfinite(value) for value in (
        mean_difference, var_lower, var_upper, lower_component,
        upper_component, standard_error, denominator,
    )):
        return {"accepted": False, "p_value": None, "reason": "numerical_overflow"}
    if standard_error == 0.0:
        # A zero estimated standard error makes the Welch reference test
        # undefined: the sample provides no variance estimate for inference.
        # Do not turn a deterministic sample mean difference into p=0.
        return {
            "accepted": False,
            "p_value": None,
            "reason": "zero_residual_variance",
            "n_lower": n_lower,
            "n_upper": n_upper,
            "mean_residual_difference": mean_difference,
        }
    else:
        statistic = mean_difference / standard_error
        if not isfinite(statistic):
            return {"accepted": False, "p_value": None, "reason": "numerical_overflow"}
        if denominator > 0.0:
            # Normalize before squaring: finite variance components can have
            # a finite Welch denominator while their unscaled sum-of-squares
            # overflows. The ratio is invariant to this common rescaling.
            scaled_sum = scaled_lower + scaled_upper
            degrees_of_freedom = scaled_sum * scaled_sum / denominator
        else:
            degrees_of_freedom = float(n_lower + n_upper - 2)
        try:
            p_value = _student_t_two_sided_p(statistic, degrees_of_freedom)
        except (ArithmeticError, OverflowError, ValueError, FloatingPointError):
            return {
                "accepted": False,
                "p_value": None,
                "reason": "p_value_numerical_failure",
                "n_lower": n_lower,
                "n_upper": n_upper,
            }
        if not isfinite(p_value) or not 0.0 <= p_value <= 1.0:
            return {
                "accepted": False,
                "p_value": None,
                "reason": "p_value_numerical_failure",
                "n_lower": n_lower,
                "n_upper": n_upper,
            }
    # The ratio is undefined when either sample variance is zero. Use JSON-safe
    # null rather than Infinity, which is not part of the JSON standard.
    variance_ratio = None
    if min(var_lower, var_upper) > 0.0:
        with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
            ratio = max(var_lower, var_upper) / min(var_lower, var_upper)
        if isfinite(ratio):
            variance_ratio = float(ratio)
    return {
        "accepted": bool(p_value < alpha),
        "p_value": float(p_value),
        "statistic": float(statistic),
        "degrees_of_freedom": float(degrees_of_freedom),
        "mean_residual_difference": mean_difference,
        "standard_error": float(standard_error),
        "lower_residual_variance": var_lower,
        "upper_residual_variance": var_upper,
        "residual_variance_ratio": variance_ratio,
        "n_lower": n_lower,
        "n_upper": n_upper,
        "alpha": float(alpha),
        "p_value_method": "two-sided Welch t with Welch-Satterthwaite degrees of freedom",
        "reason": "mean_difference_detected" if p_value < alpha else "no_mean_difference_detected",
    }
