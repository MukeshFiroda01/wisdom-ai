import numpy as np
import pytest

from research.nra_event.benchmark_contextual_alternative_nulls import _sample
from research.nra_event.benchmark_g1_dimension_sweep import run


def test_null_sampler_adds_requested_noise_predictors_without_changing_response_shape():
    x, y = _sample(
        np.random.default_rng(17), "high_dimensional_selection", 200, 0.04,
        feature_count=48,
    )
    assert x.shape == (200, 48)
    assert y.shape == (200,)
    assert np.isfinite(x).all()
    assert np.isfinite(y).all()


def test_null_sampler_rejects_feature_count_below_core_dimension():
    with pytest.raises(ValueError, match=">= 12"):
        _sample(
            np.random.default_rng(18), "high_dimensional_selection", 100, 0.04,
            feature_count=11,
        )


def test_dimension_sweep_validates_dimensions_and_seed_count():
    with pytest.raises(ValueError, match=">= 12"):
        run(tuple(range(10)), feature_counts=(8,))
    with pytest.raises(ValueError, match="ten unique"):
        run((1, 2, 3), feature_counts=(12,))


def test_dimension_sweep_reports_predeclared_null_task_counts():
    result = run(
        tuple(range(10, 20)),
        feature_counts=(12, 24),
        tasks_per_seed=1,
        train_size=100,
        validation_size=100,
    )
    assert result["protocol"]["total_null_tasks"] == 20
    assert [row["feature_count"] for row in result["results"]] == [12, 24]
    assert all(row["tasks_requested"] == 10 for row in result["results"])
    assert all(row["false_accept_rate_all_null_tasks"]["estimate"] is not None for row in result["results"])


@pytest.mark.parametrize(
    "family",
    [
        "true_switch",
        "homoskedastic_correlated",
        "heteroskedastic_independent",
        "heteroskedastic_correlated",
        "smooth_nonlinear",
        "heavy_tail_contamination",
        "high_dimensional_selection",
        "wide_null_selection",
    ],
)
def test_dimension_sweep_uses_common_random_numbers_for_core_and_response(family):
    x12, y12 = _sample(
        np.random.default_rng(9127), family, 80, 0.04, feature_count=12
    )
    x48, y48 = _sample(
        np.random.default_rng(9127), family, 80, 0.04, feature_count=48
    )
    np.testing.assert_array_equal(x12, x48[:, :12])
    np.testing.assert_array_equal(y12, y48)
    assert x48.shape == (80, 48)


def test_wide_null_selection_family_is_actually_64_dimensional():
    from research.nra_event.benchmark_contextual_alternative_nulls import FAMILIES

    assert "wide_null_selection" in FAMILIES
    x, y = _sample(
        np.random.default_rng(2201), "wide_null_selection", 100, 0.04,
        feature_count=64,
    )
    assert x.shape == (100, 64)
    assert y.shape == (100,)


def test_g1_alternative_null_interval_resamples_independent_seed_clusters():
    from research.nra_event.benchmark_contextual_alternative_nulls import (
        _seed_cluster_interval,
    )

    rows = [
        {"seed": 1, "accepted": 0, "proposed": 5, "tested": 4},
        {"seed": 2, "accepted": 1, "proposed": 10, "tested": 8},
        {"seed": 3, "accepted": 0, "proposed": 0, "tested": 0},
        {"seed": 4, "accepted": 1, "proposed": 5, "tested": 5},
    ]
    result = _seed_cluster_interval(
        rows, tasks_per_seed=10, replicates=2000, seed=12345
    )
    estimate = result["all_requested_mean"]
    interval = result["all_requested_95_ci"]
    assert estimate == pytest.approx(0.05)
    assert len(interval) == 2
    assert 0.0 <= interval[0] <= estimate <= interval[1] <= 1.0
    assert result["among_proposed_pooled"] == pytest.approx(2 / 20)
    assert len(result["among_proposed_95_ci"]) == 2
    assert result["among_proposed_valid_bootstrap_fraction"] >= 0.95
    assert result["among_tested_pooled"] == pytest.approx(2 / 17)
    assert len(result["among_tested_95_ci"]) == 2
    assert result["among_tested_valid_bootstrap_fraction"] >= 0.95
