import numpy as np

from research.nra_event.noisy_sparse_affine_discovery import (
    discover_noisy_sparse_affine_map,
)


def test_recovers_sparse_support_with_measurement_noise():
    rng = np.random.default_rng(20261217)
    x = rng.normal(size=(500, 8))
    y = 1.5 + 2.0 * x[:, 1] - 0.7 * x[:, 4]
    y += rng.normal(scale=0.05, size=len(y))
    examples = [(row, (target,)) for row, target in zip(x, y)]

    model = discover_noisy_sparse_affine_map(
        examples, max_features=3, ambiguity_delta_bic=2.0
    )
    assert model is not None
    assert model.outputs[0].features == (1, 4)
    assert abs(model.outputs[0].coefficients[0] - 1.5) < 0.02
    assert abs(model.outputs[0].coefficients[1] - 2.0) < 0.02
    assert abs(model.outputs[0].coefficients[2] + 0.7) < 0.02
    assert model.outputs[0].residual_rms < 0.06


def test_abstains_when_correlated_features_are_not_identifiable():
    rng = np.random.default_rng(7)
    z = rng.normal(size=200)
    x = np.column_stack((z, z, rng.normal(size=200)))
    y = 3.0 + 2.0 * z
    examples = [(row, (target,)) for row, target in zip(x, y)]

    assert discover_noisy_sparse_affine_map(
        examples, max_features=2, ambiguity_delta_bic=2.0
    ) is None


def test_rejects_invalid_numeric_examples():
    assert discover_noisy_sparse_affine_map(
        [((1.0, float("nan")), (2.0,)), ((2.0, 3.0), (4.0,))],
        max_features=1,
    ) is None


def test_rejects_non_finite_ambiguity_thresholds():
    examples = [((0.0, 1.0), (2.0,)), ((1.0, 0.0), (3.0,)), ((2.0, 1.0), (4.0,))]
    for threshold in (float("nan"), float("inf"), float("-inf"), None, 10**10000):
        assert discover_noisy_sparse_affine_map(
            examples, max_features=1, ambiguity_delta_bic=threshold
        ) is None


def test_sparse_discovery_rejects_invalid_max_features_and_malformed_rows():
    examples = [((0.0,), (1.0,)), ((1.0,), (2.0,)), ((2.0,), (3.0,))]
    for max_features in (-1, 1.5, True, "1"):
        assert discover_noisy_sparse_affine_map(examples, max_features=max_features) is None
    for malformed in ([((),)], [(1.0,)], [None]):
        assert discover_noisy_sparse_affine_map(malformed) is None


def test_ambiguous_global_baseline_mode_returns_deterministic_minimum_bic_model():
    rng = np.random.default_rng(20261222)
    x0 = rng.normal(size=120)
    x = np.column_stack((x0, x0))
    y = 1.5 + 2.0 * x0 + rng.normal(scale=0.05, size=len(x0))
    examples = [(row, (float(target),)) for row, target in zip(x, y)]

    assert discover_noisy_sparse_affine_map(examples, max_features=1) is None
    permissive = discover_noisy_sparse_affine_map(
        examples, max_features=1, allow_ambiguous=True
    )
    assert permissive is not None
    assert permissive.outputs[0].features in {(0,), (1,)}
    assert discover_noisy_sparse_affine_map(
        examples, max_features=1, allow_ambiguous="yes"
    ) is None


def test_sparse_discovery_rejects_boolean_ambiguity_threshold():
    examples = [((0.0,), (1.0,)), ((1.0,), (2.0,)), ((2.0,), (3.0,))]
    assert discover_noisy_sparse_affine_map(examples, ambiguity_delta_bic=True) is None
