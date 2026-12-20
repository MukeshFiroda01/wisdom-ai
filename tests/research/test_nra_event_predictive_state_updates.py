"""Tests for predictive and incremental state-update baselines."""
import numpy as np
import pytest

from research.nra_event.benchmark_predictive_state_updates import run as run_predictive_benchmark
from research.nra_event.predictive_state_updates import (
    DiagonalTransition,
    fit_diagonal_transition,
    memoize_prefix_states,
    predictive_updates_with_correction,
    predictive_updates_with_sparse_observations,
    replay_every_prefix,
    root_mean_squared_error,
    update_incrementally,
)


def test_fits_diagonal_affine_transition_from_noise_free_sequence():
    rng = np.random.default_rng(41)
    events = rng.normal(size=(200, 3))
    expected = DiagonalTransition(
        np.array([0.7, 0.8, 0.9]),
        np.array([0.2, -0.3, 0.5]),
        np.array([0.01, 0.02, -0.01]),
    )
    states = [np.array([0.2, -0.1, 0.3])]
    for event in events:
        states.append(expected.step(states[-1], event))
    fitted = fit_diagonal_transition(events, np.stack(states))
    np.testing.assert_allclose(fitted.decay, expected.decay, atol=1e-10)
    np.testing.assert_allclose(fitted.gain, expected.gain, atol=1e-10)
    np.testing.assert_allclose(fitted.bias, expected.bias, atol=1e-10)


def test_replay_incremental_and_prefix_cache_agree():
    rng = np.random.default_rng(42)
    events = rng.normal(size=(30, 4))
    initial = np.zeros(4)
    transition = DiagonalTransition(
        np.full(4, 0.8), np.full(4, 0.2), np.zeros(4)
    )
    replay = replay_every_prefix(events, initial, transition)
    incremental = update_incrementally(events, initial, transition)
    memoized = memoize_prefix_states(events, initial, transition)
    np.testing.assert_allclose(replay.states, incremental.states, atol=1e-12)
    np.testing.assert_allclose(memoized.states, incremental.states, atol=1e-12)
    assert replay.transition_evaluations == 30 * 31 // 2
    assert incremental.transition_evaluations == 30
    assert memoized.transition_evaluations == 30
    assert memoized.retained_state_count == 31
    assert incremental.retained_state_count == 1


def test_observation_correction_reduces_error_after_transition_shift():
    events = np.ones((20, 1))
    initial = np.zeros(1)
    learned = DiagonalTransition(np.array([0.8]), np.array([0.1]), np.zeros(1))
    actual = np.zeros((20, 1))
    state = initial.copy()
    for index in range(20):
        gain = 0.1 if index < 5 else 0.8
        state = 0.8 * state + gain * events[index]
        actual[index] = state
    observations = actual.copy()
    uncorrected = update_incrementally(events, initial, learned)
    corrected = predictive_updates_with_correction(
        events, initial, learned, observations, correction_threshold=0.05
    )
    assert corrected.corrections > 0
    assert corrected.observation_checks == len(events)
    assert root_mean_squared_error(corrected.states, actual) < root_mean_squared_error(
        uncorrected.states, actual
    )


def test_rejects_rank_deficient_training_and_bad_observation_shape():
    events = np.ones((10, 2))
    states = np.zeros((11, 2))
    with pytest.raises(ValueError):
        fit_diagonal_transition(events, states)
    transition = DiagonalTransition(np.ones(2), np.ones(2), np.zeros(2))
    with pytest.raises(ValueError):
        predictive_updates_with_correction(
            events, np.zeros(2), transition, np.zeros((9, 2)), 0.1
        )


def test_predictive_state_benchmark_smoke_and_oracle_reference():
    result = run_predictive_benchmark(
        tasks=1, dimensions=2, train_steps=40, test_steps=30,
        change_at=12, observation_noise=0.0, seed=17,
    )
    assert result["tasks"] == 1
    assert result["mean_rmse"]["oracle_incremental_after_change"] < 1e-10
    assert result["mean_transition_evaluations_per_task"]["predictive_correction"] == 30


def test_sparse_observation_schedule_checks_only_scheduled_steps():
    events = np.ones((11, 1))
    observations = np.full((11, 1), 100.0)
    transition = DiagonalTransition(np.array([1.0]), np.array([0.0]), np.zeros(1))
    result = predictive_updates_with_sparse_observations(
        events, np.zeros(1), transition, observations,
        correction_threshold=0.1, observation_stride=5,
    )
    assert result.observation_checks == 2
    assert result.corrections == 1
    np.testing.assert_allclose(result.states[[0, 1, 2, 3, 4], 0], [0, 0, 0, 0, 100])
    np.testing.assert_allclose(result.states[[5, 6, 7, 8, 9], 0], [100, 100, 100, 100, 100])
    assert result.states[10, 0] == 100


def test_sparse_observation_stride_one_matches_per_step_correction():
    rng = np.random.default_rng(71)
    events = rng.normal(size=(17, 3))
    transition = DiagonalTransition(
        np.full(3, 0.8), np.full(3, 0.2), np.zeros(3)
    )
    initial = np.zeros(3)
    observations = rng.normal(size=(17, 3))
    dense = predictive_updates_with_correction(
        events, initial, transition, observations, 0.25
    )
    sparse = predictive_updates_with_sparse_observations(
        events, initial, transition, observations, 0.25, 1
    )
    np.testing.assert_allclose(sparse.states, dense.states)
    assert sparse.observation_checks == dense.observation_checks
    assert sparse.corrections == dense.corrections


@pytest.mark.parametrize("stride", [0, -1, 1.5, True])
def test_sparse_observation_rejects_invalid_stride(stride):
    transition = DiagonalTransition(np.ones(1), np.ones(1), np.zeros(1))
    with pytest.raises(ValueError):
        predictive_updates_with_sparse_observations(
            np.ones((3, 1)), np.zeros(1), transition, np.zeros((3, 1)), 0.1, stride
        )


def test_sparse_observation_ignores_unscheduled_nonfinite_rows():
    transition = DiagonalTransition(np.ones(1), np.ones(1), np.zeros(1))
    observations = np.zeros((4, 1))
    observations[0] = np.nan  # not scheduled when stride is 2
    result = predictive_updates_with_sparse_observations(
        np.zeros((4, 1)), np.zeros(1), transition, observations, 0.1, 2
    )
    assert result.observation_checks == 2
    observations[1] = np.nan  # scheduled observation must be rejected
    with pytest.raises(ValueError):
        predictive_updates_with_sparse_observations(
            np.zeros((4, 1)), np.zeros(1), transition, observations, 0.1, 2
        )


@pytest.mark.parametrize("change_at", [-1, 31, 1.5, True])
def test_predictive_benchmark_rejects_invalid_change_point(change_at):
    with pytest.raises(ValueError):
        run_predictive_benchmark(
            tasks=1, dimensions=1, train_steps=20, test_steps=30,
            change_at=change_at, observation_noise=0.0, seed=19,
        )


@pytest.mark.parametrize("observation_noise", [-0.1, float("nan"), float("inf")])
def test_predictive_benchmark_rejects_invalid_observation_noise(observation_noise):
    with pytest.raises(ValueError):
        run_predictive_benchmark(
            tasks=1, dimensions=1, train_steps=20, test_steps=30,
            change_at=10, observation_noise=observation_noise, seed=19,
        )
