"""Online reuse of recurring affine operating modes.

This is an intentionally narrow, interpretable systems-identification
primitive. It receives input/output observations, never latent mode labels.
A mode is admitted only after a candidate fit is validated on later samples.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Sequence


@dataclass(frozen=True)
class AffineMode:
    weights: tuple[float, ...]
    intercept: float
    observations: int

    def predict(self, values: Sequence[float]) -> float:
        if len(values) != len(self.weights):
            raise ValueError("input dimension does not match mode")
        return self.intercept + sum(w * x for w, x in zip(self.weights, values))


def _solve(matrix: list[list[float]], rhs: list[float]) -> list[float] | None:
    """Gaussian elimination with partial pivoting; returns None if singular."""
    n = len(rhs)
    a = [row[:] + [rhs[i]] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: abs(a[row][col]))
        if abs(a[pivot][col]) < 1e-10:
            return None
        a[col], a[pivot] = a[pivot], a[col]
        scale = a[col][col]
        for j in range(col, n + 1):
            a[col][j] /= scale
        for row in range(n):
            if row == col:
                continue
            factor = a[row][col]
            for j in range(col, n + 1):
                a[row][j] -= factor * a[col][j]
    return [a[i][n] for i in range(n)]


def fit_affine(examples: Sequence[tuple[Sequence[float], float]]) -> AffineMode | None:
    """Fit a full-rank affine model by least squares via normal equations."""
    if not examples:
        return None
    dimensions = len(examples[0][0])
    width = dimensions + 1
    if dimensions < 1 or any(len(x) != dimensions for x, _ in examples):
        return None
    gram = [[0.0] * width for _ in range(width)]
    cross = [0.0] * width
    for x, y in examples:
        row = (1.0, *(float(v) for v in x))
        if not all(isfinite(v) for v in (*row, float(y))):
            return None
        for i in range(width):
            cross[i] += row[i] * float(y)
            for j in range(width):
                gram[i][j] += row[i] * row[j]
    solution = _solve(gram, cross)
    if solution is None:
        return None
    return AffineMode(tuple(solution[1:]), solution[0], len(examples))


@dataclass
class _Candidate:
    examples: list[tuple[tuple[float, ...], float]]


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

    def predict(self, values: Sequence[float]) -> tuple[float, int] | None:
        if len(values) != self.dimensions:
            raise ValueError("input dimension does not match library")
        if not self.modes:
            return None
        scored = [(abs(mode.predict(values)), i, mode.predict(values)) for i, mode in enumerate(self.modes)]
        # Residual-based selection requires y, so prediction() is deliberately
        # not exposed as a mode selector. This method is a neutral prior only.
        _, index, value = min(scored, key=lambda item: item[1])
        return value, index

    def observe(self, values: Sequence[float], target: float) -> tuple[float | None, int | None, str]:
        """Return (pre-update prediction, selected mode, outcome)."""
        x = tuple(float(v) for v in values)
        y = float(target)
        if len(x) != self.dimensions or not all(isfinite(v) for v in (*x, y)):
            raise ValueError("observation must be finite and match input dimension")

        if self.modes:
            predictions = [(abs(mode.predict(x) - y), i, mode.predict(x))
                           for i, mode in enumerate(self.modes)]
            error, index, prediction = min(predictions, key=lambda item: (item[0], item[1]))
            if error <= self.tolerance:
                if self.last_mode is not None and index != self.last_mode:
                    self.reuse_count += 1
                self.last_mode = index
                return prediction, index, "reused" if index != self.last_mode else "matched"

        self.quarantine.append((x, y))
        if len(self.quarantine) > self.max_quarantine:
            self.quarantine.pop(0)
        needed = self.min_candidate_samples
        if len(self.quarantine) < needed:
            return None, None, "quarantined"

        split = len(self.quarantine) - (needed // 2)
        training = self.quarantine[:split]
        validation = self.quarantine[split:]
        candidate = fit_affine(training)
        if candidate is None:
            if len(self.quarantine) >= self.max_quarantine:
                self.quarantine.clear()
                self.rejected_candidates += 1
            return None, None, "candidate_rank_deficient"

        if any(abs(candidate.predict(vx) - vy) > self.tolerance for vx, vy in validation):
            # Keep a bounded rolling candidate window; no model admitted.
            self.quarantine = self.quarantine[-(needed - 1):]
            self.rejected_candidates += 1
            return None, None, "candidate_rejected"

        if len(self.modes) >= self.max_modes:
            return None, None, "library_full"
        self.modes.append(candidate)
        new_index = len(self.modes) - 1
        self.admission_count += 1
        self.last_mode = new_index
        self.quarantine.clear()
        return candidate.predict(x), new_index, "new_mode"
