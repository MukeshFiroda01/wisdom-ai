import numpy as np

from research.nra_event.stability_sparse_affine import (
    discover_stable_noisy_sparse_affine_map,
)


def _examples(seed: int = 4, noise: float = 0.02):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(180, 7))
    y = 0.8 + 1.7 * x[:, 1] - 0.4 * x[:, 5]
    y += rng.normal(scale=noise, size=len(y))
    return [(row, (target,)) for row, target in zip(x, y)]


def test_bootstrap_stability_accepts_clear_sparse_support():
    result = discover_stable_noisy_sparse_affine_map(
        _examples(), max_features=2, bootstrap_replicates=24,
        minimum_frequency=0.75, seed=91,
    )
    assert result.accepted
    assert result.model is not None
    assert result.model.outputs[0].features == (1, 5)
    assert result.support_frequencies[0][1] >= 0.75


def test_bootstrap_stability_rejects_invalid_configuration():
    result = discover_stable_noisy_sparse_affine_map(
        _examples(), bootstrap_replicates=0
    )
    assert not result.accepted
    assert result.model is None


def test_bootstrap_stability_rejects_too_few_valid_resamples(monkeypatch):
    import research.nra_event.stability_sparse_affine as module

    original = module.discover_noisy_sparse_affine_map
    calls = 0

    def intermittently_invalid(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            return original(*args, **kwargs)
        return None

    monkeypatch.setattr(
        module, "discover_noisy_sparse_affine_map", intermittently_invalid
    )
    result = module.discover_stable_noisy_sparse_affine_map(
        _examples(), bootstrap_replicates=10, minimum_valid_fraction=0.7,
        seed=19,
    )
    assert not result.accepted
    assert result.model is None

def test_benchmark_metrics_expose_wrong_acceptances_and_abstentions():
    from research.nra_event.benchmark_stability_sparse_affine import _metrics

    result = _metrics(accepted=8, correct=6, tasks=10)
    assert result["wrong_accepted"] == 2
    assert result["abstentions"] == 2
    assert result["coverage"] == 0.8
    assert result["selective_accuracy"] == 0.75
    assert result["false_discovery_fraction_among_accepts"] == 0.25
    assert result["wrong_acceptance_wilson_95"] is not None


def test_benchmark_metrics_handle_zero_acceptances():
    from research.nra_event.benchmark_stability_sparse_affine import _metrics

    result = _metrics(accepted=0, correct=0, tasks=10)
    assert result["wrong_accepted"] == 0
    assert result["coverage"] == 0.0
    assert result["selective_accuracy"] is None
    assert result["false_discovery_fraction_among_accepts"] is None

