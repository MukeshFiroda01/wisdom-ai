"""Compare replay, incremental, memoized and error-triggered state updates."""
from __future__ import annotations

import argparse
import json

import numpy as np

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


def _make_process(seed: int, dimensions: int, train_steps: int, test_steps: int,
                  change_at: int, observation_noise: float):
    rng = np.random.default_rng(seed)
    events = rng.normal(size=(train_steps + test_steps, dimensions))
    decay_before = rng.uniform(0.65, 0.92, size=dimensions)
    gain_before = rng.uniform(0.15, 0.55, size=dimensions)
    decay_after = np.clip(decay_before + rng.normal(0.08, 0.04, size=dimensions), 0.2, 0.98)
    gain_after = np.clip(gain_before + rng.normal(0.18, 0.08, size=dimensions), 0.05, 0.9)
    bias = rng.normal(0.0, 0.01, size=dimensions)
    states = np.zeros((len(events) + 1, dimensions), dtype=np.float64)
    for index, event in enumerate(events):
        if index < train_steps + change_at:
            decay, gain = decay_before, gain_before
        else:
            decay, gain = decay_after, gain_after
        states[index + 1] = decay * states[index] + gain * event + bias
    observations = states[train_steps + 1:] + rng.normal(
        0.0, observation_noise, size=(test_steps, dimensions)
    )
    train_events = events[:train_steps]
    train_states = states[:train_steps + 1]
    test_events = events[train_steps:]
    true_test_states = states[train_steps + 1:]
    oracle = DiagonalTransition(decay_after, gain_after, bias)
    # The oracle is only used as a lower-bound reference after the change point.
    return train_events, train_states, test_events, true_test_states, observations, oracle


def run(tasks: int = 12, dimensions: int = 8, train_steps: int = 160,
        test_steps: int = 500, change_at: int = 180,
        observation_noise: float = 0.015, seed: int = 20261218) -> dict:
    if tasks < 1 or dimensions < 1 or train_steps < 10 or test_steps < 1:
        raise ValueError("tasks/dimensions/test_steps must be positive and training sufficiently long")
    if isinstance(change_at, (bool, np.bool_)) or not isinstance(change_at, (int, np.integer)) or not 0 <= change_at <= test_steps:
        raise ValueError("change_at must be an integer in [0, test_steps]")
    if not np.isfinite(observation_noise) or observation_noise < 0:
        raise ValueError("observation_noise must be finite and non-negative")
    thresholds = (0.05, 0.15, 0.35)
    observation_strides = (1, 5, 10, 25, 50)
    rows = []
    for task in range(tasks):
        (train_events, train_states, test_events, truth, observations,
         oracle_transition) = _make_process(
            seed + task, dimensions, train_steps, test_steps, change_at,
            observation_noise,
        )
        learned = fit_diagonal_transition(train_events, train_states)
        initial = train_states[-1]
        replay = replay_every_prefix(test_events, initial, learned)
        incremental = update_incrementally(test_events, initial, learned)
        memoized = memoize_prefix_states(test_events, initial, learned)
        oracle_states = np.empty_like(truth)
        oracle_state = initial.copy()
        for index, event in enumerate(test_events):
            transition = learned if index < change_at else oracle_transition
            oracle_state = transition.step(oracle_state, event)
            oracle_states[index] = oracle_state
        row = {
            "task": task,
            "dimensions": dimensions,
            "test_steps": test_steps,
            "change_point_in_test": change_at,
            "full_replay": {
                "rmse": root_mean_squared_error(replay.states, truth),
                "transition_evaluations": replay.transition_evaluations,
                "retained_state_count": replay.retained_state_count,
            },
            "learned_incremental": {
                "rmse": root_mean_squared_error(incremental.states, truth),
                "transition_evaluations": incremental.transition_evaluations,
                "retained_state_count": incremental.retained_state_count,
            },
            "memoized_prefix": {
                "rmse": root_mean_squared_error(memoized.states, truth),
                "transition_evaluations": memoized.transition_evaluations,
                "retained_state_count": memoized.retained_state_count,
                "retained_state_bytes_float64": memoized.retained_state_count * dimensions * 8,
            },
            "oracle_incremental_after_change": {
                "rmse": root_mean_squared_error(oracle_states, truth),
                "transition_evaluations": test_steps,
            },
            "predictive_correction": [],
            "sparse_observation_correction": [],
        }
        for threshold in thresholds:
            predictive = predictive_updates_with_correction(
                test_events, initial, learned, observations, threshold
            )
            row["predictive_correction"].append({
                "threshold": threshold,
                "rmse": root_mean_squared_error(predictive.states, truth),
                "transition_evaluations": predictive.transition_evaluations,
                "observation_checks": predictive.observation_checks,
                "corrections": predictive.corrections,
                "retained_state_count": predictive.retained_state_count,
            })
        for stride in observation_strides:
            for threshold in thresholds:
                sparse = predictive_updates_with_sparse_observations(
                    test_events, initial, learned, observations, threshold, stride
                )
                row["sparse_observation_correction"].append({
                    "observation_stride": stride,
                    "threshold": threshold,
                    "rmse": root_mean_squared_error(sparse.states, truth),
                    "transition_evaluations": sparse.transition_evaluations,
                    "observation_checks": sparse.observation_checks,
                    "corrections": sparse.corrections,
                    "retained_state_count": sparse.retained_state_count,
                })
        rows.append(row)

    def avg(path):
        values = []
        for row in rows:
            value = row
            for key in path:
                value = value[key]
            values.append(float(value))
        return float(np.mean(values))

    summary = {
        "tasks": tasks,
        "dimensions": dimensions,
        "train_steps": train_steps,
        "test_steps": test_steps,
        "change_point_in_test": change_at,
        "observation_noise_std": observation_noise,
        "mean_rmse": {
            "full_replay": avg(["full_replay", "rmse"]),
            "learned_incremental": avg(["learned_incremental", "rmse"]),
            "memoized_prefix": avg(["memoized_prefix", "rmse"]),
            "oracle_incremental_after_change": avg(["oracle_incremental_after_change", "rmse"]),
            "predictive_correction_by_threshold": {
                str(threshold): float(np.mean([
                    next(item["rmse"] for item in row["predictive_correction"]
                         if item["threshold"] == threshold)
                    for row in rows
                ]))
                for threshold in thresholds
            },
        },
        "sparse_observation_mean_rmse": {
            str(stride): {
                str(threshold): float(np.mean([
                    next(item["rmse"] for item in row["sparse_observation_correction"]
                         if item["observation_stride"] == stride and item["threshold"] == threshold)
                    for row in rows
                ]))
                for threshold in thresholds
            }
            for stride in observation_strides
        },
        "mean_observation_checks_per_task": {
            str(stride): int(np.floor(test_steps / stride))
            for stride in observation_strides
        },
        "mean_transition_evaluations_per_task": {
            "full_replay": avg(["full_replay", "transition_evaluations"]),
            "learned_incremental": avg(["learned_incremental", "transition_evaluations"]),
            "memoized_prefix": avg(["memoized_prefix", "transition_evaluations"]),
            "predictive_correction": test_steps,
        },
        "interpretation": [
            "Replay repeats every prefix and is intentionally quadratic.",
            "Incremental update is the fair computational baseline for a known transition.",
            "Prefix memoization has the same append arithmetic as incremental update but retains O(Td) state.",
            "Per-step predictive correction checks every observation; sparse schedules reduce observation reads but may increase drift error.",
            "Sparse observation checks are counted separately from transition evaluations; sensor generation/communication energy is not measured.",
            "The post-change oracle knows the new transition and is a lower-bound reference, not a learned method.",
        ],
        "limitations": [
            "Synthetic diagonal affine dynamics only.",
            "A single abrupt transition change; no high-dimensional nonlinear dynamics.",
            "Sparse schedules inspect only selected rows, but the benchmark does not measure physical sensor activation or communication energy.",
            "Transition evaluations are algorithmic counts, not wall-clock latency, energy, or hardware FLOPs.",
        ],
        "tasks_detail": rows,
    }
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=12)
    parser.add_argument("--dimensions", type=int, default=8)
    parser.add_argument("--train-steps", type=int, default=160)
    parser.add_argument("--test-steps", type=int, default=500)
    parser.add_argument("--change-at", type=int, default=180)
    parser.add_argument("--observation-noise", type=float, default=0.015)
    parser.add_argument("--seed", type=int, default=20261218)
    args = parser.parse_args()
    print(json.dumps(run(
        args.tasks, args.dimensions, args.train_steps, args.test_steps,
        args.change_at, args.observation_noise, args.seed,
    ), indent=2))
