"""Tests for the independent dynamical intervention domain."""
import numpy as np
import pytest

from research.nra_event.dynamical_intervention import (
    fit_transition_model,
    generate_transitions,
    run_transfer,
)


def test_randomized_control_breaks_latent_disturbance_association():
    observed = generate_transitions(5000, 11, intervention_rate=0.0)
    randomized = generate_transitions(5000, 12, intervention_rate=1.0)
    observed_corr = np.corrcoef(observed.control, observed.disturbance)[0, 1]
    randomized_corr = np.corrcoef(randomized.control, randomized.disturbance)[0, 1]
    assert observed_corr > 0.98
    assert abs(randomized_corr) < 0.05


def test_intervention_supported_fit_improves_heldout_interventional_prediction():
    result = run_transfer(seed=31, observational_samples=2000,
                          intervention_samples=1000, test_samples=3000)
    assert result["baseline_interventional_rmse"] > 1.0
    assert result["matched_baseline_interventional_rmse"] > 1.0
    assert result["intervention_supported_rmse"] < result["matched_baseline_interventional_rmse"]
    assert result["matched_relative_rmse_reduction"] > 0.4
    assert np.allclose(result["intervention_supported_coefficients"], [0.7, 1.4], atol=0.08)


def test_invalid_transition_sample_count_is_rejected():
    with pytest.raises(ValueError):
        generate_transitions(True, 1, intervention_rate=0.5)


def test_transition_fit_recovers_known_coefficients_with_randomized_inputs():
    data = generate_transitions(10000, 91, intervention_rate=1.0)
    model = fit_transition_model(data)
    assert np.allclose(model.coefficients, [0.7, 1.4], atol=0.03)
