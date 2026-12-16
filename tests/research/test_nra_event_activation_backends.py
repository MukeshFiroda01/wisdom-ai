"""Correctness checks for incremental/dense/CSR activation comparisons."""
import pytest

pytest.importorskip("scipy")

from research.nra_event.benchmark_activation_backends import run_case


def test_incremental_dense_and_csr_activation_backends_match():
    result = run_case(
        n=48,
        degree=5,
        active_fraction=0.1,
        changed_fraction=0.1,
        repeats=1,
        seed=113,
    )
    assert result["exact_output_equivalence"] is True
    assert set(result["median_update_ms"]) == {
        "nra_incremental_full_output",
        "nra_incremental_sparse_delta",
        "numpy_dense_blas_recompute",
        "scipy_csr_recompute",
    }
    assert result["payload_bytes"]["numpy_dense"] == 48 * 48 * 4
    assert result["payload_bytes"]["scipy_csr_data_indices_indptr"] > 0
