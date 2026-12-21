from __future__ import annotations

import numpy as np
import pytest

from research.nra_event.causal_intervention import (
    fit_linear_mechanism,
    generate_environment,
    run_intervention_transfer,
)


def test_intervention_breaks_proxy_correlation_without_changing_hidden_cause():
    observed = generate_environment(4000, 10, intervention_rate=0.0)
    randomized = generate_environment(4000, 11, intervention_rate=1.0)
    assert not observed.intervened.any()
    assert randomized.intervened.all()
    obs_corr = np.corrcoef(observed.features[:, 0], observed.features[:, 1])[0, 1]
    int_corr = np.corrcoef(randomized.features[:, 0], randomized.features[:, 1])[0, 1]
    assert abs(obs_corr) > 0.9
    assert abs(int_corr) < 0.1


def test_intervention_supported_mechanism_transfers_better_than_observational_fit():
    result = run_intervention_transfer(
        seed=31, observational_samples=5000,
        intervention_samples=5000, test_samples=3000,
    )
    assert result["intervention_supported_rmse"] < result["baseline_interventional_rmse"]
    assert result["intervention_supported_rmse"] < 0.35


def test_linear_mechanism_rejects_invalid_training_shapes():
    with pytest.raises(ValueError):
        fit_linear_mechanism(np.ones((3, 2)), np.ones(2))
    with pytest.raises(ValueError):
        fit_linear_mechanism(np.ones((3, 2)), np.array([1.0, 2.0, np.nan]))


def test_environment_rejects_invalid_intervention_rate():
    with pytest.raises(ValueError):
        generate_environment(10, 1, intervention_rate=1.1)
