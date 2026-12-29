from research.nra_event import benchmark_contextual_global_baseline_sensitivity as sensitivity
from types import SimpleNamespace


def _candidate():
    rule = lambda features, coefficients: SimpleNamespace(
        features=features, coefficients=coefficients
    )
    return SimpleNamespace(
        lower=SimpleNamespace(outputs=(rule((1, 3), (1.2, 2.0, -0.5)),)),
        upper=SimpleNamespace(outputs=(rule((2, 4), (-0.7, -1.5, 0.8)),)),
        context_feature=0,
        threshold=0.0,
    )


def test_sensitivity_compares_identical_examples_without_changing_strict_rule(monkeypatch):
    seen = []
    sample_x = [[float(i), 0.0] for i in range(80)]
    sample_y = [float(i % 7) for i in range(80)]

    def fake_sample(rng, family, n, noise):
        assert family == "true_switch"
        assert n == 80
        return sample_x, sample_y

    def fake_discover(examples, **kwargs):
        seen.append((examples, kwargs["allow_ambiguous_global_baseline"]))
        return _candidate(), "accepted", object()

    monkeypatch.setattr(sensitivity, "_sample", fake_sample)
    monkeypatch.setattr(
        sensitivity,
        "_discover_contextual_sparse_affine_map_with_global_model",
        fake_discover,
    )

    result = sensitivity.run(seed=20261231, tasks=1, train_size=80)

    assert len(seen) == 2
    assert seen[0][0] == seen[1][0]
    assert seen[0][1] is False
    assert seen[1][1] is True
    assert result["modes"]["strict"]["exact"] == 1
    assert result["modes"]["minimum_bic_global_baseline"]["exact"] == 1
    assert result["protocol"]["strict_rule_unchanged"] is True
    assert result["protocol"]["diagnostic_is_not_gate_evidence"] is True


def test_sensitivity_counts_abstentions_separately(monkeypatch):
    def fake_sample(rng, family, n, noise):
        return [[float(i), 0.0] for i in range(n)], [float(i % 5) for i in range(n)]

    def fake_discover(examples, **kwargs):
        return None, "ambiguous_global_support", object()

    monkeypatch.setattr(sensitivity, "_sample", fake_sample)
    monkeypatch.setattr(
        sensitivity,
        "_discover_contextual_sparse_affine_map_with_global_model",
        fake_discover,
    )

    result = sensitivity.run(seed=20261231, tasks=2, train_size=80)
    for mode in result["modes"].values():
        assert mode["exact"] == 0
        assert mode["candidate"] == 0
        assert mode["abstentions"] == {"ambiguous_global_support": 2}


def test_sensitivity_rejects_invalid_task_count():
    import pytest

    with pytest.raises(ValueError):
        sensitivity.run(seed=20261231, tasks=0, train_size=80)
