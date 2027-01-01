"""Cross-domain contract tests for the frozen G4 estimator."""
import numpy as np
import pytest

from research.nra_event.g4_shared_estimator import fit_linear_with_intercept
from research.nra_event import causal_intervention as static_domain
from research.nra_event import dynamical_intervention as temporal_domain
from research.nra_event import intervention_policy_learning as policy_domain


def test_shared_solver_recovers_known_linear_map():
    x = np.asarray([[-2.0, 1.0], [-1.0, 0.0], [0.0, 1.0], [1.0, 2.0], [2.0, -1.0]])
    y = 3.0 * x[:, 0] - 2.0 * x[:, 1] + 4.0
    coef, intercept = fit_linear_with_intercept(x, y)
    np.testing.assert_allclose(coef, [3.0, -2.0], atol=1e-12)
    assert intercept == pytest.approx(4.0, abs=1e-12)


def test_all_three_domain_adapters_delegate_to_the_same_solver(monkeypatch):
    calls = []
    original = fit_linear_with_intercept

    def spy(features, target):
        calls.append((np.asarray(features).shape, np.asarray(target).shape))
        return original(features, target)

    monkeypatch.setattr(static_domain, "fit_linear_with_intercept", spy)
    monkeypatch.setattr(temporal_domain, "fit_linear_with_intercept", spy)
    monkeypatch.setattr(policy_domain, "fit_linear_with_intercept", spy)

    static = static_domain.generate_environment(500, 101, intervention_rate=1.0)
    static_domain.fit_linear_mechanism(static.features, static.target)

    temporal = temporal_domain.generate_transitions(500, 102, intervention_rate=1.0)
    temporal_domain.fit_transition_model(temporal)

    rng = np.random.default_rng(103)
    x, _, arm, y = policy_domain._intervention_sample(rng, 1000)
    policy_domain._fit_arm_models(x, arm, y)

    assert len(calls) == 4  # static:1, temporal:1, dispatch:one fit per arm
    assert all(rows >= cols + 1 for (rows, cols), _ in calls)
    assert all(target_shape == (feature_shape[0],) for feature_shape, target_shape in calls)


@pytest.mark.parametrize(
    "features,target",
    [
        (np.ones(5), np.ones(5)),
        (np.ones((5, 2)), np.ones(4)),
        (np.ones((2, 2)), np.ones(2)),
        (np.asarray([[np.nan], [1.0]]), np.asarray([1.0, 2.0])),
        (np.asarray([[1.0], [2.0]]), np.asarray([1.0, np.inf])),
    ],
)
def test_shared_solver_rejects_invalid_or_underspecified_inputs(features, target):
    with pytest.raises(ValueError):
        fit_linear_with_intercept(features, target)
