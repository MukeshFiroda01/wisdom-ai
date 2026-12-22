"""Intervention-supported one-step dynamical system identification.

This is a second G4 benchmark domain: temporal state transitions with a
latent disturbance that confounds an observed control input. It is deliberately
separate from the static hidden-confounder regression experiment.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class TransitionData:
    state: FloatArray
    control: FloatArray
    next_state: FloatArray
    disturbance: FloatArray
    intervened: NDArray[np.bool_]


@dataclass(frozen=True)
class TransitionModel:
    coefficients: FloatArray
    intercept: float

    def predict(self, state: FloatArray, control: FloatArray) -> FloatArray:
        state = np.asarray(state, dtype=np.float64)
        control = np.asarray(control, dtype=np.float64)
        if state.ndim != 1 or control.shape != state.shape:
            raise ValueError("state and control must be matching vectors")
        if not np.all(np.isfinite(state)) or not np.all(np.isfinite(control)):
            raise ValueError("state and control must be finite")
        return self.coefficients[0] * state + self.coefficients[1] * control + self.intercept


def generate_transitions(
    samples: int,
    seed: int,
    *,
    intervention_rate: float,
    state_persistence: float = 0.7,
    control_effect: float = 1.4,
    disturbance_effect: float = 2.0,
    noise_scale: float = 0.2,
) -> TransitionData:
    """Generate s[t+1]=a*s[t]+b*u[t]+c*z[t]+epsilon.

    Observational controls satisfy u=z+small noise, so the control coefficient
    is confounded by the latent disturbance z. Intervened controls are sampled
    independently of z. The state is sampled independently of the current
    disturbance, making the one-step structural equation identifiable.
    """
    if isinstance(samples, bool) or not isinstance(samples, int) or samples < 10:
        raise ValueError("samples must be an integer >= 10")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if not np.isfinite(intervention_rate) or not 0.0 <= intervention_rate <= 1.0:
        raise ValueError("intervention_rate must be between zero and one")
    for name, value in (
        ("state_persistence", state_persistence),
        ("control_effect", control_effect),
        ("disturbance_effect", disturbance_effect),
        ("noise_scale", noise_scale),
    ):
        if not np.isfinite(value):
            raise ValueError(f"{name} must be finite")
    if noise_scale <= 0:
        raise ValueError("noise_scale must be positive")

    rng = np.random.default_rng(seed)
    state = rng.normal(size=samples)
    disturbance = rng.normal(size=samples)
    control = disturbance + rng.normal(scale=0.15, size=samples)
    intervened = rng.random(samples) < intervention_rate
    control[intervened] = rng.normal(scale=1.5, size=int(intervened.sum()))
    next_state = (
        state_persistence * state
        + control_effect * control
        + disturbance_effect * disturbance
        + rng.normal(scale=noise_scale, size=samples)
    )
    return TransitionData(
        state.astype(np.float64),
        control.astype(np.float64),
        next_state.astype(np.float64),
        disturbance.astype(np.float64),
        intervened.astype(np.bool_),
    )


def fit_transition_model(data: TransitionData) -> TransitionModel:
    design = np.column_stack((data.state, data.control, np.ones(data.state.size)))
    if design.ndim != 2 or design.shape[0] < 4 or not np.all(np.isfinite(design)):
        raise ValueError("invalid transition design")
    if data.next_state.shape != data.state.shape or not np.all(np.isfinite(data.next_state)):
        raise ValueError("invalid next-state values")
    solution, _, _, _ = np.linalg.lstsq(design, data.next_state, rcond=None)
    if not np.all(np.isfinite(solution)):
        raise ValueError("non-finite transition fit")
    return TransitionModel(solution[:2].astype(np.float64), float(solution[2]))


def rmse(predicted: FloatArray, actual: FloatArray) -> float:
    predicted = np.asarray(predicted, dtype=np.float64)
    actual = np.asarray(actual, dtype=np.float64)
    if predicted.shape != actual.shape or predicted.size == 0:
        raise ValueError("predicted and actual must have the same non-empty shape")
    if not np.all(np.isfinite(predicted)) or not np.all(np.isfinite(actual)):
        raise ValueError("values must be finite")
    return float(np.sqrt(np.mean(np.square(predicted - actual))))


def run_transfer(
    seed: int = 31,
    observational_samples: int = 2000,
    intervention_samples: int = 1000,
    test_samples: int = 2000,
) -> dict[str, object]:
    observed = generate_transitions(
        observational_samples, seed, intervention_rate=0.0
    )
    # Sample-size-matched observational control: same number of training rows
    # as the intervention-supported estimator, but still confounded.
    matched_observed = generate_transitions(
        intervention_samples, seed + 300_000, intervention_rate=0.0
    )
    interventions = generate_transitions(
        intervention_samples, seed + 100_000, intervention_rate=1.0
    )
    test = generate_transitions(
        test_samples, seed + 200_000, intervention_rate=1.0
    )
    baseline = fit_transition_model(observed)
    matched_baseline = fit_transition_model(matched_observed)
    # Use randomized transitions alone for the intervention-identified fit;
    # pooling confounded observational rows would reintroduce omitted-variable bias.
    supported = fit_transition_model(interventions)
    baseline_error = rmse(baseline.predict(test.state, test.control), test.next_state)
    matched_baseline_error = rmse(
        matched_baseline.predict(test.state, test.control), test.next_state
    )
    supported_error = rmse(supported.predict(test.state, test.control), test.next_state)
    return {
        "seed": seed,
        "observational_samples": observational_samples,
        "intervention_samples": intervention_samples,
        "test_samples": test_samples,
        "true_coefficients": [0.7, 1.4],
        "observational_coefficients": baseline.coefficients.tolist(),
        "matched_observational_coefficients": matched_baseline.coefficients.tolist(),
        "intervention_supported_coefficients": supported.coefficients.tolist(),
        "baseline_interventional_rmse": baseline_error,
        "matched_baseline_interventional_rmse": matched_baseline_error,
        "intervention_supported_rmse": supported_error,
        "relative_rmse_reduction": (
            (baseline_error - supported_error) / baseline_error
            if baseline_error else 0.0
        ),
        "matched_relative_rmse_reduction": (
            (matched_baseline_error - supported_error) / matched_baseline_error
            if matched_baseline_error else 0.0
        ),
        "scope": (
            "Synthetic one-step temporal system-identification domain with a "
            "known latent disturbance; not general control discovery."
        ),
    }
