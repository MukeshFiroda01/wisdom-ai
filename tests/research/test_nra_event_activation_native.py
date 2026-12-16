"""Correctness smoke test for the optional compiled activation backend."""
import pytest

pytest.importorskip("numba")
pytest.importorskip("scipy")

from research.nra_event.benchmark_activation_native import run_case


def test_native_event_backend_matches_python_dense_and_csr():
    result = run_case(
        n=64,
        degree=5,
        active_fraction=0.125,
        changed_fraction=0.0625,
        repeats=1,
        seed=127,
    )
    assert result["exact_output_equivalence"] is True
    assert set(result["update_ms"]) == {
        "numba_native_sparse_delta",
        "numba_native_full_output",
        "python_incremental_full_output",
        "numpy_dense_blas",
        "scipy_csr",
    }
    assert result["payload_bytes"]["native_arrays"] > 0
