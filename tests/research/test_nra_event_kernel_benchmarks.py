"""Correctness gates for optimized NRA sparse/dense kernel baselines."""
from __future__ import annotations

import numpy as np
import pytest

scipy_sparse = pytest.importorskip("scipy.sparse")

from research.nra_event.benchmark_kernels import run_case


@pytest.mark.parametrize(
    ("nodes", "degree", "active"),
    [(32, 2, 1), (64, 5, 8), (96, 20, 48)],
)
def test_event_numpy_and_csr_outputs_are_identical(nodes: int, degree: int, active: int) -> None:
    result = run_case(nodes, degree, active, repeats=1, seed=101)
    assert result["exact_output_equivalence"] is True
    assert result["event_edge_visits"] == active * degree
    assert result["csr_nnz"] == nodes * degree
    assert result["dense_float32_payload_bytes"] == nodes * nodes * 4
