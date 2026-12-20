"""Intervention-based mechanism transfer experiments for NRA.

This module tests whether interventions reveal a stable predictive mechanism
when an observational feature is only a proxy for a hidden common cause.
It does not perform general causal discovery.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class LinearMechanism:
    coefficients: FloatArray
    intercept: float

    def predict(self, features: FloatArray) -> FloatArray:
        values = np.asarray(features, dtype=np.float64)
        if values.ndim != 2 or values.shape[1] != self.coefficients.size:
            raise ValueError("features must be a matrix matching fitted dimensions")
        if not np.all(np.isfinite(values)):
            raise ValueError("features must be finite")
        return values @ self.coefficients + self.intercept


@dataclass(frozen=True)
class EnvironmentData:
    features: FloatArray
    target: FloatArray
    intervened: NDArray[np.bool_]


def generate_environment(
    samples: int,
    seed: int,
    *,
    intervention_rate: float,
    confounder_strength: float = 3.0,
    intervention_scale: float = 1.5,
) -> EnvironmentData:
    """Generate Y=2U+noise with X0 and X2 as correlated proxies for U.

    In observational rows X0=U+noise. On intervention rows X0 is randomized
    independently of U. X2 remains a proxy for U in both regimes. Therefore
    the X0 association with Y is non-causal and should disappear under do(X0).
    """
    if isinstance(samples, bool) or not isinstance(samples, int) or samples < 2:
        raise ValueError("samples must be an integer >= 2")
    if not 0.0 <= intervention_rate <= 1.0:
        raise ValueError("intervention_rate must be between zero and one")
    if not np.isfinite(confounder_strength) or confounder_strength < 0:
        raise ValueError("confounder_strength must be finite and non-negative")
    if not np.isfinite(intervention_scale) or intervention_scale <= 0:
        raise ValueError("intervention_scale must be finite and positive")

    rng = np.random.default_rng(seed)
    common = rng.normal(size=samples)
    x0 = common + rng.normal(scale=0.15, size=samples)
    intervened = rng.random(samples) < intervention_rate
    x0[intervened] = rng.normal(
        scale=intervention_scale, size=int(intervened.sum())
    )
    x2 = confounder_strength * common + rng.normal(scale=0.35, size=samples)
    target = 2.0 * common + rng.normal(scale=0.2, size=samples)
    return EnvironmentData(
        np.column_stack((x0, x2)).astype(np.float64),
        target.astype(np.float64),
        intervened.astype(np.bool_),
    )


def fit_linear_mechanism(features: FloatArray, target: FloatArray) -> LinearMechanism:
    """Fit an ordinary least-squares predictor with an intercept."""
    x = np.asarray(features, dtype=np.float64)
    y = np.asarray(target, dtype=np.float64)
    if x.ndim != 2 or y.ndim != 1 or x.shape[0] != y.size or y.size < x.shape[1] + 1:
        raise ValueError("incompatible features/target or insufficient samples")
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        raise ValueError("training data must be finite")
    design = np.column_stack((x, np.ones(x.shape[0])))
    solution, _, _, _ = np.linalg.lstsq(design, y, rcond=None)
    return LinearMechanism(solution[:-1].astype(np.float64), float(solution[-1]))


def rmse(predicted: FloatArray, actual: FloatArray) -> float:
    predicted = np.asarray(predicted, dtype=np.float64)
    actual = np.asarray(actual, dtype=np.float64)
    if predicted.shape != actual.shape or predicted.size == 0:
        raise ValueError("predicted and actual must have the same non-empty shape")
    if not np.all(np.isfinite(predicted)) or not np.all(np.isfinite(actual)):
        raise ValueError("values must be finite")
    return float(np.sqrt(np.mean(np.square(predicted - actual))))


def run_intervention_transfer(
    seed: int = 31,
    observational_samples: int = 5000,
    intervention_samples: int = 5000,
    test_samples: int = 3000,
) -> dict[str, object]:
    """Compare observational-only fitting with intervention-supported fitting."""
    observational = generate_environment(
        observational_samples, seed, intervention_rate=0.0
    )
    interventions = generate_environment(
        intervention_samples, seed + 1, intervention_rate=1.0
    )
    test = generate_environment(
        test_samples, seed + 2, intervention_rate=1.0
    )
    baseline = fit_linear_mechanism(observational.features, observational.target)
    combined_x = np.vstack((observational.features, interventions.features))
    combined_y = np.concatenate((observational.target, interventions.target))
    invariant = fit_linear_mechanism(combined_x, combined_y)
    baseline_error = rmse(baseline.predict(test.features), test.target)
    invariant_error = rmse(invariant.predict(test.features), test.target)
    return {
        "seed": seed,
        "observational_samples": observational_samples,
        "intervention_samples": intervention_samples,
        "test_samples": test_samples,
        "baseline_observational_coefficients": baseline.coefficients.tolist(),
        "intervention_supported_coefficients": invariant.coefficients.tolist(),
        "baseline_interventional_rmse": baseline_error,
        "intervention_supported_rmse": invariant_error,
        "relative_rmse_reduction": (
            (baseline_error - invariant_error) / baseline_error
            if baseline_error else 0.0
        ),
        "scope": (
            "Known synthetic hidden-confounder generator; tests whether "
            "interventions expose a non-causal proxy. Not causal discovery."
        ),
    }
