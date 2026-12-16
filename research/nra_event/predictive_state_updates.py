"""Predictive and incremental state-update baselines for streaming systems.

This module deliberately separates:
- replay from the beginning for every prefix,
- one-pass incremental updates using a fitted transition,
- prefix-state memoization (same arithmetic, extra retained state),
- learned prediction with observation-triggered state correction.

The benchmark is a controlled diagonal affine state-space process. It is not a
general intelligence model and makes no claim that learned prediction beats an
exact incremental update when the true transition is already known.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class DiagonalTransition:
    decay: FloatArray
    gain: FloatArray
    bias: FloatArray

    @property
    def dimensions(self) -> int:
        return int(self.decay.size)

    def step(self, state: FloatArray, event: FloatArray) -> FloatArray:
        state = np.asarray(state, dtype=np.float64)
        event = np.asarray(event, dtype=np.float64)
        if state.shape != (self.dimensions,) or event.shape != (self.dimensions,):
            raise ValueError("state and event dimensions must match transition")
        return self.decay * state + self.gain * event + self.bias


@dataclass(frozen=True)
class UpdateRun:
    states: FloatArray
    transition_evaluations: int
    observation_checks: int = 0
    corrections: int = 0
    retained_state_count: int = 1


def _validated_sequence(events: FloatArray, initial_state: FloatArray) -> tuple[FloatArray, FloatArray]:
    events = np.asarray(events, dtype=np.float64)
    initial_state = np.asarray(initial_state, dtype=np.float64)
    if events.ndim != 2 or initial_state.ndim != 1:
        raise ValueError("events must be 2D and initial_state must be 1D")
    if events.shape[1] != initial_state.size or initial_state.size < 1:
        raise ValueError("event and state dimensions must match and be non-empty")
    if not np.all(np.isfinite(events)) or not np.all(np.isfinite(initial_state)):
        raise ValueError("events and initial state must be finite")
    return events, initial_state


def fit_diagonal_transition(events: FloatArray, states: FloatArray) -> DiagonalTransition:
    """Fit x[t+1] = decay*x[t] + gain*u[t] + bias independently per dimension."""
    events = np.asarray(events, dtype=np.float64)
    states = np.asarray(states, dtype=np.float64)
    if events.ndim != 2 or states.ndim != 2:
        raise ValueError("events and states must be 2D")
    if states.shape[0] != events.shape[0] + 1 or states.shape[1] != events.shape[1]:
        raise ValueError("states must contain one more row than events")
    if events.shape[1] < 1 or not np.all(np.isfinite(events)) or not np.all(np.isfinite(states)):
        raise ValueError("training arrays must be finite and non-empty")
    decay = np.empty(events.shape[1], dtype=np.float64)
    gain = np.empty(events.shape[1], dtype=np.float64)
    bias = np.empty(events.shape[1], dtype=np.float64)
    for dimension in range(events.shape[1]):
        design = np.column_stack((
            states[:-1, dimension],
            events[:, dimension],
            np.ones(events.shape[0]),
        ))
        coefficients, _, rank, _ = np.linalg.lstsq(
            design, states[1:, dimension], rcond=None
        )
        if rank < 3:
            raise ValueError(
                f"training data do not identify transition coefficients for dimension {dimension}"
            )
        decay[dimension], gain[dimension], bias[dimension] = coefficients
    return DiagonalTransition(decay=decay, gain=gain, bias=bias)


def replay_every_prefix(
    events: FloatArray, initial_state: FloatArray, transition: DiagonalTransition
) -> UpdateRun:
    """Recompute every prefix from the initial state; intentionally quadratic."""
    events, initial_state = _validated_sequence(events, initial_state)
    if transition.dimensions != initial_state.size:
        raise ValueError("transition dimension mismatch")
    output = np.empty((events.shape[0], initial_state.size), dtype=np.float64)
    evaluations = 0
    for end in range(1, events.shape[0] + 1):
        state = initial_state.copy()
        for event in events[:end]:
            state = transition.step(state, event)
            evaluations += 1
        output[end - 1] = state
    return UpdateRun(output, evaluations, retained_state_count=1)


def update_incrementally(
    events: FloatArray, initial_state: FloatArray, transition: DiagonalTransition
) -> UpdateRun:
    """Apply one transition per event, retaining only the current state."""
    events, state = _validated_sequence(events, initial_state)
    if transition.dimensions != state.size:
        raise ValueError("transition dimension mismatch")
    output = np.empty((events.shape[0], state.size), dtype=np.float64)
    for index, event in enumerate(events):
        state = transition.step(state, event)
        output[index] = state
    return UpdateRun(output, events.shape[0], retained_state_count=1)


def memoize_prefix_states(
    events: FloatArray, initial_state: FloatArray, transition: DiagonalTransition
) -> UpdateRun:
    """Cache every exact prefix state; append work is incremental, memory is O(Td)."""
    events, state = _validated_sequence(events, initial_state)
    if transition.dimensions != state.size:
        raise ValueError("transition dimension mismatch")
    cache = [state.copy()]
    for event in events:
        state = transition.step(state, event)
        cache.append(state.copy())
    output = np.stack(cache[1:]) if events.shape[0] else np.empty((0, state.size))
    return UpdateRun(
        output,
        events.shape[0],
        retained_state_count=len(cache),
    )


def predictive_updates_with_correction(
    events: FloatArray,
    initial_state: FloatArray,
    transition: DiagonalTransition,
    observations: FloatArray,
    correction_threshold: float,
) -> UpdateRun:
    """Predict each next state and reset to an observation only above threshold.

    An observation is checked at every step. The threshold controls state resets,
    not observation availability; observation-check cost must therefore be
    counted even when no correction occurs.
    """
    events, state = _validated_sequence(events, initial_state)
    observations = np.asarray(observations, dtype=np.float64)
    if transition.dimensions != state.size or observations.shape != events.shape:
        raise ValueError("transition and observation dimensions must match events")
    if not np.all(np.isfinite(observations)):
        raise ValueError("observations must be finite")
    if correction_threshold < 0 or not np.isfinite(correction_threshold):
        raise ValueError("correction_threshold must be finite and non-negative")
    output = np.empty_like(observations)
    corrections = 0
    for index, (event, observation) in enumerate(zip(events, observations)):
        predicted = transition.step(state, event)
        if np.linalg.norm(observation - predicted) > correction_threshold:
            state = observation.copy()
            corrections += 1
        else:
            state = predicted
        output[index] = state
    return UpdateRun(
        output,
        events.shape[0],
        observation_checks=events.shape[0],
        corrections=corrections,
        retained_state_count=1,
    )



def predictive_updates_with_sparse_observations(
    events: FloatArray,
    initial_state: FloatArray,
    transition: DiagonalTransition,
    observations: FloatArray,
    correction_threshold: float,
    observation_stride: int,
) -> UpdateRun:
    """Predict every event, but inspect observations only at scheduled steps.

    A stride of k checks indices k-1, 2k-1, ... . A trailing partial interval
    is not force-checked. Unscheduled observation rows are never read.
    """
    events, state = _validated_sequence(events, initial_state)
    observations = np.asarray(observations, dtype=np.float64)
    if transition.dimensions != state.size or observations.shape != events.shape:
        raise ValueError("transition and observation dimensions must match events")
    if correction_threshold < 0 or not np.isfinite(correction_threshold):
        raise ValueError("correction_threshold must be finite and non-negative")
    if isinstance(observation_stride, (bool, np.bool_)) or not isinstance(
        observation_stride, (int, np.integer)
    ) or observation_stride < 1:
        raise ValueError("observation_stride must be a positive integer")
    scheduled_observations = observations[observation_stride - 1::observation_stride]
    if not np.all(np.isfinite(scheduled_observations)):
        raise ValueError("scheduled observations must be finite")
    output = np.empty_like(observations)
    checks = corrections = 0
    for index, event in enumerate(events):
        state = transition.step(state, event)
        if (index + 1) % observation_stride == 0:
            checks += 1
            if np.linalg.norm(observations[index] - state) > correction_threshold:
                state = observations[index].copy()
                corrections += 1
        output[index] = state
    return UpdateRun(
        output,
        events.shape[0],
        observation_checks=checks,
        corrections=corrections,
        retained_state_count=1,
    )

def root_mean_squared_error(predicted: FloatArray, actual: FloatArray) -> float:
    predicted = np.asarray(predicted, dtype=np.float64)
    actual = np.asarray(actual, dtype=np.float64)
    if predicted.shape != actual.shape or predicted.size == 0:
        raise ValueError("predicted and actual must have the same non-empty shape")
    return float(np.sqrt(np.mean(np.square(predicted - actual))))
