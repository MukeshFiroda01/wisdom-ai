"""One frozen OLS-with-intercept fitting primitive shared across G4 domains.

Domain adapters may choose rows and construct feature matrices, but they must
not implement a different estimator. This module is deliberately small so
that cross-domain reuse can be audited by code identity and tests.
"""
from __future__ import annotations

import numpy as np


def fit_linear_with_intercept(features: np.ndarray, target: np.ndarray) -> tuple[np.ndarray, float]:
    """Fit ordinary least squares with an unpenalized intercept.

    Returns (feature_coefficients, intercept). Inputs are finite 2-D/1-D
    float64 arrays with at least p+1 rows. Uses NumPy's same SVD-backed
    least-squares solver across every domain; no domain-specific tuning.
    """
    x = np.asarray(features, dtype=np.float64)
    y = np.asarray(target, dtype=np.float64)
    if x.ndim != 2 or y.ndim != 1 or x.shape[0] != y.size:
        raise ValueError("features must be 2-D and target a matching 1-D vector")
    if x.shape[0] < x.shape[1] + 1:
        raise ValueError("insufficient observations for an intercept fit")
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        raise ValueError("features and target must be finite")
    design = np.column_stack((x, np.ones(x.shape[0], dtype=np.float64)))
    solution, _, _, _ = np.linalg.lstsq(design, y, rcond=None)
    if solution.shape != (x.shape[1] + 1,) or not np.all(np.isfinite(solution)):
        raise FloatingPointError("shared OLS solver produced an invalid solution")
    return solution[:-1].astype(np.float64), float(solution[-1])
