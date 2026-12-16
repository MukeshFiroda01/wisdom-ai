import numpy as np

from research.nra_event.contextual_sparse_affine import (
    discover_contextual_sparse_affine_map,
)


def _make_examples(seed=17, noise=0.01, count=500):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(count, 5))
    y = np.where(
        x[:, 0] <= 0,
        1.2 + 2.0 * x[:, 1] - 0.5 * x[:, 3],
        -0.7 - 1.5 * x[:, 2] + 0.8 * x[:, 4],
    )
    y += rng.normal(scale=noise, size=count)
    return [(row, (target,)) for row, target in zip(x, y)]


def test_discovers_context_gated_sparse_affine_regimes():
    model = discover_contextual_sparse_affine_map(
        _make_examples(), max_features=2, minimum_improvement_bic=6.0
    )
    assert model is not None
    assert model.context_feature == 0
    for context in (-2.0, -0.2, 0.2, 2.0):
        x = np.array([context, 0.4, -0.3, 1.2, 0.7])
        expected = (
            1.2 + 2.0*x[1] - 0.5*x[3]
            if context <= model.threshold
            else -0.7 - 1.5*x[2] + 0.8*x[4]
        )
        assert abs(model.apply(x)[0] - expected) < 0.03
    assert model.parameter_count <= 12


def test_rejects_single_global_affine_mechanism():
    rng = np.random.default_rng(5)
    x = rng.normal(size=(400, 5))
    y = 2.0 + 0.4*x[:, 1] - 1.1*x[:, 3] + rng.normal(scale=0.02, size=len(x))
    examples = [(row, (target,)) for row, target in zip(x, y)]
    assert discover_contextual_sparse_affine_map(examples, max_features=2) is None


def test_rejects_malformed_examples():
    assert discover_contextual_sparse_affine_map([((1.0, 2.0), (1.0,)), ((1.0,), (2.0,))]) is None
