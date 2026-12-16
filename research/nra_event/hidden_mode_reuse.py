"""Online reuse of recurring affine operating modes.

This is an intentionally narrow, interpretable systems-identification
primitive. It receives input/output observations, never latent mode labels.
A mode is admitted only after a candidate fit is validated on later samples.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Sequence

import numpy as np


@dataclass(frozen=True)
class AffineMode:
    weights: tuple[float, ...]
    intercept: float
    observations: int

    def predict(self, values: Sequence[float]) -> float:
        if len(values) != len(self.weights):
            raise ValueError("input dimension does not match mode")
        return self.intercept + sum(w * x for w, x in zip(self.weights, values))


def fit_affine(examples: Sequence[tuple[Sequence[float], float]]) -> AffineMode | None:
    """Fit a full-rank affine model using SVD-backed least squares.

    Avoids normal equations, which square the design matrix condition number.
    """
    if not examples:
        return None
    dimensions = len(examples[0][0])
    width = dimensions + 1
    if dimensions < 1 or any(len(x) != dimensions for x, _ in examples):
        return None

    design_rows: list[tuple[float, ...]] = []
    targets: list[float] = []
    for x, y in examples:
        row = (1.0, *(float(v) for v in x))
        target = float(y)
        if not all(isfinite(v) for v in (*row, target)):
            return None
        design_rows.append(row)
        targets.append(target)

    design = np.asarray(design_rows, dtype=np.float64)
    target_array = np.asarray(targets, dtype=np.float64)
    coefficients, _, rank, _ = np.linalg.lstsq(design, target_array, rcond=None)
    if rank < width:
        return None
    return AffineMode(
        weights=tuple(float(value) for value in coefficients[1:]),
        intercept=float(coefficients[0]),
        observations=len(examples),
    )

class HiddenModeLibrary:
    """Prediction-first model library with quarantine and recurrence reuse.

    Existing models are immutable after admission in this first version.
    Samples not explained by any stored model enter a bounded quarantine.
    A candidate is fitted on the first half and validated on the second half.
    """

    def __init__(
        self,
        dimensions: int,
        *,
        residual_tolerance: float = 1e-6,
        min_candidate_samples: int | None = None,
        max_modes: int = 16,
        max_quarantine: int = 512,
    ) -> None:
        if dimensions < 1 or residual_tolerance < 0 or max_modes < 1:
            raise ValueError("invalid learner configuration")
        self.dimensions = dimensions
        self.tolerance = residual_tolerance
        self.min_candidate_samples = min_candidate_samples or 2 * (dimensions + 1)
        if self.min_candidate_samples < 2 * (dimensions + 1):
            raise ValueError("candidate sample count must allow fit and validation")
        self.max_modes = max_modes
        self.max_quarantine = max_quarantine
        self.modes: list[AffineMode] = []
        self.quarantine: list[tuple[tuple[float, ...], float]] = []
        self.last_mode: int | None = None
        self.reuse_count = 0
        self.admission_count = 0
        self.rejected_candidates = 0

    def observe(self, values: Sequence[float], target: float) -> tuple[float | None, int | None, str]:
        """Return (pre-update prediction, selected mode, outcome)."""
        x = tuple(float(v) for v in values)
        y = float(target)
        if len(x) != self.dimensions or not all(isfinite(v) for v in (*x, y)):
            raise ValueError("observation must be finite and match input dimension")

        # Prediction is made from the previously active model before y is
        # inspected. The observed target is used only for post-prediction
        # regime assignment and change detection.
        pre_prediction = (
            self.modes[self.last_mode].predict(x)
            if self.last_mode is not None else None
        )
        if self.modes:
            scored = [(abs(mode.predict(x) - y), i) for i, mode in enumerate(self.modes)]
            error, index = min(scored, key=lambda item: (item[0], item[1]))
            if error <= self.tolerance:
                switched = self.last_mode is not None and index != self.last_mode
                if switched:
                    self.reuse_count += 1
                self.last_mode = index
                self.quarantine.clear()
                return pre_prediction, index, "reused" if switched else "matched"

        self.quarantine.append((x, y))
        if len(self.quarantine) > self.max_quarantine:
            self.quarantine.pop(0)
        needed = self.min_candidate_samples
        if len(self.quarantine) < needed:
            return pre_prediction, None, "quarantined"

        split = len(self.quarantine) - (needed // 2)
        training = self.quarantine[:split]
        validation = self.quarantine[split:]
        candidate = fit_affine(training)
        if candidate is None:
            if len(self.quarantine) >= self.max_quarantine:
                self.quarantine.clear()
                self.rejected_candidates += 1
            return pre_prediction, None, "candidate_rank_deficient"

        if any(abs(candidate.predict(vx) - vy) > self.tolerance for vx, vy in validation):
            # Keep a bounded rolling candidate window; no model admitted.
            self.quarantine = self.quarantine[-(needed - 1):]
            self.rejected_candidates += 1
            return pre_prediction, None, "candidate_rejected"

        if len(self.modes) >= self.max_modes:
            return pre_prediction, None, "library_full"
        self.modes.append(candidate)
        new_index = len(self.modes) - 1
        self.admission_count += 1
        self.last_mode = new_index
        self.quarantine.clear()
        return pre_prediction, new_index, "new_mode"
