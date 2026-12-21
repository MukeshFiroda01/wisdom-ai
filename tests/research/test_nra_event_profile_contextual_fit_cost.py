import numpy as np

from research.nra_event.contextual_sparse_affine import (
    discover_contextual_sparse_affine_map_with_reason,
)
from research.nra_event.profile_contextual_fit_cost import profile_task


def test_profiler_counts_real_fit_calls_without_changing_discovery():
    rng = np.random.default_rng(9917)
    x = rng.normal(size=(80, 3))
    y = (1.0 + 1.5 * x[:, 0] - 0.7 * x[:, 2] + rng.normal(0, 0.03, 80))[:, None]
    examples = [(row, tuple(target)) for row, target in zip(x, y)]

    expected_model, expected_reason = discover_contextual_sparse_affine_map_with_reason(
        examples, max_features=2, minimum_improvement_bic=6.0
    )
    measured = profile_task(examples, max_features=2, minimum_improvement_bic=6.0)
    actual_model, actual_reason = discover_contextual_sparse_affine_map_with_reason(
        examples, max_features=2, minimum_improvement_bic=6.0
    )

    assert measured["fit_attempts"] > 0
    assert measured["elapsed_seconds"] >= 0
    assert actual_reason == expected_reason == measured["discovery_reason"]
    assert (actual_model is None) == (expected_model is None)
    if expected_model is not None:
        assert actual_model == expected_model


def test_profiler_rejects_invalid_run_parameters():
    import pytest

    with pytest.raises(ValueError):
        from research.nra_event.profile_contextual_fit_cost import run
        run(tasks_per_family=0)


def test_profiler_rejects_nonfinite_noise_and_invalid_sizes():
    import pytest

    from research.nra_event.profile_contextual_fit_cost import run

    for noise in (float("nan"), float("inf"), float("-inf"), 0.0, -0.1, None, "0.1", True):
        with pytest.raises(ValueError):
            run(noise=noise)
    with pytest.raises(ValueError):
        run(train_size=59)
    with pytest.raises(ValueError):
        run(train_size=60.5)
    with pytest.raises(ValueError):
        run(tasks_per_family=1.5)
