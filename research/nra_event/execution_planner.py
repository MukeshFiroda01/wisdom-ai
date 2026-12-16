"""Profile-calibrated backend selection for sparse activation workloads.

This planner only chooses among backends already implemented and benchmarked.
It is a research prototype, not a claim of universal optimality.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np

BACKENDS = (
    "numba_native_sparse_delta",
    "numba_native_full_output",
    "numpy_dense_blas",
    "scipy_csr",
)


@dataclass(frozen=True)
class Workload:
    nodes: int
    degree: int
    active_fraction: float
    changed_fraction: float


@dataclass
class LatencyModel:
    coefficients: dict[str, np.ndarray]

    @staticmethod
    def features(workload: Workload) -> np.ndarray:
        if workload.nodes <= 1 or workload.degree <= 0:
            raise ValueError("nodes must exceed one and degree must be positive")
        if not 0 < workload.active_fraction <= 1:
            raise ValueError("active_fraction must be in (0, 1]")
        if not 0 < workload.changed_fraction <= 1:
            raise ValueError("changed_fraction must be in (0, 1]")
        return np.asarray([
            1.0,
            np.log(workload.nodes),
            np.log(workload.degree),
            np.log(workload.active_fraction),
            np.log(workload.changed_fraction),
        ], dtype=np.float64)

    @classmethod
    def fit(cls, samples: Iterable[tuple[Workload, dict[str, float]]]):
        rows = list(samples)
        if len(rows) < 5:
            raise ValueError("at least five calibration samples are required")
        x = np.vstack([cls.features(workload) for workload, _ in rows])
        models = {}
        for backend in BACKENDS:
            y = np.asarray([
                max(float(costs[backend]), 1e-9) for _, costs in rows
            ], dtype=np.float64)
            coefficients, *_ = np.linalg.lstsq(x, np.log(y), rcond=None)
            models[backend] = coefficients
        return cls(models)

    def predict_ms(self, workload: Workload) -> dict[str, float]:
        x = self.features(workload)
        return {
            backend: float(np.exp(np.clip(x @ coeff, -30.0, 30.0)))
            for backend, coeff in self.coefficients.items()
        }


def estimated_payload_bytes(workload: Workload) -> dict[str, int]:
    n = workload.nodes
    edges = n * min(workload.degree, n - 1)
    # float32 dense matrix; int32 CSR indices + float32 values + int32 row ptr.
    dense = 4 * n * n
    csr = 8 * edges + 4 * (n + 1)
    # Native arrays: int64 indptr/marks, int32 targets/touched,
    # float32 weights/scores, bool active/outputs/delta values.
    native = 8 * (n + 1) + 8 * edges + 19 * n
    return {
        "numba_native_sparse_delta": native,
        "numba_native_full_output": native,
        "numpy_dense_blas": dense,
        "scipy_csr": csr,
    }


def select_backend(
    model: LatencyModel, workload: Workload, memory_budget_bytes: int,
) -> tuple[str, dict[str, float]]:
    if memory_budget_bytes <= 0:
        raise ValueError("memory budget must be positive")
    predictions = model.predict_ms(workload)
    payload = estimated_payload_bytes(workload)
    feasible = [
        backend for backend in BACKENDS
        if payload[backend] <= memory_budget_bytes
    ]
    if not feasible:
        raise MemoryError("no backend fits the supplied memory budget")
    chosen = min(feasible, key=lambda backend: predictions[backend])
    return chosen, predictions
