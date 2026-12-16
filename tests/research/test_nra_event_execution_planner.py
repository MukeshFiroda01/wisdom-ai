import numpy as np
import pytest

from research.nra_event.execution_planner import (
    BACKENDS,
    LatencyModel,
    Workload,
    estimated_payload_bytes,
    select_backend,
)


def _samples():
    rows = []
    for n in (256, 1024):
        for degree in (4, 16):
            for active in (0.01, 0.25):
                for changed in (0.01, 0.1, 0.5):
                    w = Workload(n, degree, active, changed)
                    x = np.asarray([1, np.log(n), np.log(degree),
                                    np.log(active), np.log(changed)])
                    costs = {
                        "numba_native_sparse_delta": float(np.exp(0.1 + 0.1*x[1] + 0.1*x[2] + 0.2*x[4])),
                        "numba_native_full_output": float(np.exp(0.2 + 0.1*x[1] + 0.1*x[2] + 0.2*x[4])),
                        "numpy_dense_blas": float(np.exp(-1.0 + 0.2*x[1] + 0.1*x[2])),
                        "scipy_csr": float(np.exp(-0.5 + 0.1*x[1] + 0.1*x[2])),
                    }
                    rows.append((w, costs))
    return rows


def test_profile_model_fits_calibration_samples():
    rows = _samples()
    model = LatencyModel.fit(rows)
    predicted = model.predict_ms(rows[0][0])
    assert set(predicted) == set(BACKENDS)
    assert all(value > 0 for value in predicted.values())


def test_memory_budget_excludes_dense_backend_when_needed():
    rows = _samples()
    model = LatencyModel.fit(rows)
    workload = Workload(4096, 16, 0.25, 0.01)
    payload = estimated_payload_bytes(workload)
    chosen, _ = select_backend(model, workload, payload["scipy_csr"])
    assert chosen != "numpy_dense_blas"


def test_selector_fails_when_no_backend_fits():
    model = LatencyModel.fit(_samples())
    with pytest.raises(MemoryError):
        select_backend(model, Workload(4096, 16, 0.25, 0.1), 1)


def test_invalid_workload_is_rejected():
    model = LatencyModel.fit(_samples())
    with pytest.raises(ValueError):
        model.predict_ms(Workload(0, 4, 0.1, 0.1))
