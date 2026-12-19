"""Numerically stable residualized-feature identifiability diagnostics.

Measures how much variation in feature j remains after projecting it onto an
intercept and all other supplied features. This is not a causal-discovery rule:
symmetric collinearity can make both candidate features equally unidentified.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class FeatureIdentifiability:
    feature_index: int
    residual_fraction: float
    variance_inflation_factor: float
    residual_norm: float
    coefficient_standard_error: float | None


def residualized_feature_information(
    features: np.ndarray,
    *,
    noise_std: float | None = None,
    rcond: float | None = None,
) -> tuple[FeatureIdentifiability, ...]:
    """Compute residualized information with SVD-backed least squares.

    For feature j, Z contains an intercept and all columns except j.
    The residual is r_j = x_j - Z Z^+ x_j, computed without an explicit
    projection matrix or matrix inverse.

    residual_fraction = ||r_j||^2 / ||x_j - mean(x_j)||^2.
    VIF = 1 / residual_fraction. Optional coefficient SE is approximated by
    noise_std / ||r_j|| under homoskedastic Gaussian errors.

    This diagnostic is not proof of causal identifiability and does not alter
    the learner's BIC decision.
    """
    x = np.asarray(features, dtype=float)
    if x.ndim != 2 or x.shape[0] < 2 or x.shape[1] < 1:
        raise ValueError("features must be a 2D matrix with at least 2 rows and 1 column")
    if not np.isfinite(x).all():
        raise ValueError("features must contain only finite values")
    if noise_std is not None and (
        not np.isfinite(noise_std) or noise_std < 0
    ):
        raise ValueError("noise_std must be finite and nonnegative")
    if rcond is not None and (not np.isfinite(rcond) or rcond < 0):
        raise ValueError("rcond must be finite and nonnegative")

    n, dimensions = x.shape
    output = []
    for j in range(dimensions):
        target = x[:, j]
        centered = target - target.mean()
        total_ss = float(centered @ centered)
        others = np.delete(x, j, axis=1)
        design = np.column_stack((np.ones(n), others))
        coefficients, _, _, _ = np.linalg.lstsq(design, target, rcond=rcond)
        residual = target - design @ coefficients
        residual_norm_raw = float(np.linalg.norm(residual))
        # Treat residuals below the standard floating-point resolution of
        # this least-squares problem as numerical zero. Exact dependencies
        # otherwise appear as tiny positive VIF denominators after SVD solve.
        numerical_zero = (
            np.finfo(float).eps
            * max(design.shape)
            * max(float(np.linalg.norm(target)), 1.0)
        )
        residual_ss = (
            0.0 if residual_norm_raw <= numerical_zero
            else max(0.0, float(residual @ residual))
        )
        if total_ss <= np.finfo(float).eps * max(1.0, float(target @ target)):
            fraction = 0.0
        else:
            fraction = float(np.clip(residual_ss / total_ss, 0.0, 1.0))
        vif = float("inf") if fraction == 0.0 else 1.0 / fraction
        residual_norm = float(np.sqrt(residual_ss))
        standard_error = (
            None if noise_std is None else
            (float("inf") if residual_norm == 0.0 else float(noise_std / residual_norm))
        )
        output.append(FeatureIdentifiability(
            feature_index=j,
            residual_fraction=fraction,
            variance_inflation_factor=vif,
            residual_norm=residual_norm,
            coefficient_standard_error=standard_error,
        ))
    return tuple(output)
