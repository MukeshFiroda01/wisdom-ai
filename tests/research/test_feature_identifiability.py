import numpy as np
import pytest

from research.nra_event.feature_identifiability import (
    residualized_feature_information,
)


def test_independent_features_retain_most_variation():
    rng = np.random.default_rng(120)
    x = rng.normal(size=(2_000, 3))

    result = residualized_feature_information(x, noise_std=0.2)

    assert len(result) == 3
    assert all(item.residual_fraction > 0.95 for item in result)
    assert all(item.variance_inflation_factor < 1.06 for item in result)
    assert all(item.coefficient_standard_error is not None for item in result)


def test_duplicate_features_are_reported_as_unidentified():
    rng = np.random.default_rng(121)
    source = rng.normal(size=500)
    x = np.column_stack((source, source, rng.normal(size=500)))

    result = residualized_feature_information(x, noise_std=0.2)

    assert result[0].residual_fraction < 1e-20
    assert result[1].residual_fraction < 1e-20
    assert np.isinf(result[0].variance_inflation_factor)
    assert np.isinf(result[1].variance_inflation_factor)
    assert result[0].coefficient_standard_error == float("inf")
    assert result[1].coefficient_standard_error == float("inf")
    assert result[2].residual_fraction > 0.95


def test_near_collinearity_reduces_residualized_information_symmetrically():
    rng = np.random.default_rng(122)
    source = rng.normal(size=2_000)
    noise = rng.normal(size=2_000)
    rho = 0.9999
    correlated = rho * source + np.sqrt(1.0 - rho**2) * noise
    x = np.column_stack((source, correlated))

    result = residualized_feature_information(x)

    assert result[0].residual_fraction < 5e-4
    assert result[1].residual_fraction < 5e-4
    assert abs(result[0].residual_fraction - result[1].residual_fraction) < 1e-4


def test_residual_fraction_is_invariant_to_nonzero_feature_scaling():
    rng = np.random.default_rng(123)
    x = rng.normal(size=(300, 3))
    baseline = residualized_feature_information(x)
    scaled = residualized_feature_information(x * np.array([4.0, 0.2, -3.0]))

    np.testing.assert_allclose(
        [item.residual_fraction for item in baseline],
        [item.residual_fraction for item in scaled],
        rtol=1e-10,
        atol=1e-12,
    )


@pytest.mark.parametrize(
    "features",
    [
        np.array([1.0, 2.0]),
        np.empty((1, 2)),
        np.empty((4, 0)),
        np.array([[1.0, np.nan], [2.0, 3.0]]),
    ],
)
def test_invalid_feature_matrices_are_rejected(features):
    with pytest.raises(ValueError):
        residualized_feature_information(features)


def test_invalid_noise_and_rcond_are_rejected():
    x = np.arange(20, dtype=float).reshape(10, 2)

    with pytest.raises(ValueError):
        residualized_feature_information(x, noise_std=-0.1)
    with pytest.raises(ValueError):
        residualized_feature_information(x, rcond=-1.0)
