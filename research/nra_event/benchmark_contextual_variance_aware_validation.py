"""Evaluate contextual mean candidates against a train-fitted heteroscedastic null.

The contextual candidate is selected on training data only. Both it and the
global-mean null receive independently fitted, context-dependent Gaussian
variance models. Validation log-score differences are reported per task.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

from research.nra_event.benchmark_contextual_mean_variance import (
    _gaussian_log_score,
    _pred,
    _sample_task,
    _variance_partition,
)
from research.nra_event.contextual_sparse_affine import discover_contextual_sparse_affine_map
from research.nra_event.noisy_sparse_affine_discovery import discover_noisy_sparse_affine_map


def _global_mean_variance(x: np.ndarray, y: np.ndarray, model):
    mu = _pred(model, x)
    residual = y - mu
    split = _variance_partition(x, residual)
    if split is None:
        variance = max(float(np.mean(residual ** 2)), 1e-12)
        return mu, None, np.full(len(y), variance)
    _, feature, threshold, low, high = split
    variance = np.where(x[:, feature] <= threshold, low, high)
    return mu, (feature, threshold), variance


def _contextual_mean_variance(x: np.ndarray, y: np.ndarray, model):
    mu = _pred(model, x)
    residual = y - mu
    gate = x[:, model.context_feature] <= model.threshold
    if int(gate.sum()) < 2 or int((~gate).sum()) < 2:
        return None
    low = max(float(np.mean(residual[gate] ** 2)), 1e-12)
    high = max(float(np.mean(residual[~gate] ** 2)), 1e-12)
    return mu, (model.context_feature, model.threshold), np.where(gate, low, high)


def run(tasks: int = 30, train_size: int = 500, validation_size: int = 2000,
        seed: int = 20261225) -> dict:
    if tasks < 2 or train_size < 60 or validation_size < 2:
        raise ValueError("need >=2 tasks, >=60 training rows, and >=2 validation rows")
    rng = np.random.default_rng(seed)
    families = []
    for family in ("true_switch", "variance_only", "gradual_transition"):
        gains = []
        proposed = 0
        skipped_global = 0
        skipped_variance = 0
        for _ in range(tasks):
            xt, _, yt = _sample_task(rng, family, train_size, 0.04)
            xv, _, yv = _sample_task(rng, family, validation_size, 0.04)
            pairs = [(row, (float(value),)) for row, value in zip(xt, yt)]
            global_model = discover_noisy_sparse_affine_map(pairs, max_features=2)
            if global_model is None:
                skipped_global += 1
                continue
            global_fit = _global_mean_variance(xt, yt, global_model)
            mu0_val = _pred(global_model, xv)
            if global_fit[1] is None:
                var0_val = np.full(len(yv), global_fit[2][0])
            else:
                feature, threshold = global_fit[1]
                var0_val = np.where(xv[:, feature] <= threshold,
                                    global_fit[2][xv[:, feature] <= threshold].mean(),
                                    global_fit[2][xv[:, feature] > threshold].mean())
            contextual = discover_contextual_sparse_affine_map(
                pairs, max_features=2, minimum_improvement_bic=6.0
            )
            if contextual is None:
                continue
            proposed += 1
            contextual_fit = _contextual_mean_variance(xt, yt, contextual)
            if contextual_fit is None:
                skipped_variance += 1
                continue
            mu1_val = _pred(contextual, xv)
            feature, threshold = contextual_fit[1]
            gate = xv[:, feature] <= threshold
            low_var = float(contextual_fit[2][gate].mean()) if gate.any() else float(np.mean(contextual_fit[2]))
            high_var = float(contextual_fit[2][~gate].mean()) if (~gate).any() else float(np.mean(contextual_fit[2]))
            var1_val = np.where(gate, low_var, high_var)
            score0 = _gaussian_log_score(yv, mu0_val, var0_val)
            score1 = _gaussian_log_score(yv, mu1_val, var1_val)
            gains.append(float(np.mean(score1 - score0)))
        families.append({
            "family": family,
            "tasks_requested": tasks,
            "contextual_candidates_proposed": proposed,
            "global_model_abstained": skipped_global,
            "contextual_variance_fit_abstained": skipped_variance,
            "validation_tasks_scored": len(gains),
            "contextual_validation_wins": int(sum(value > 0.0 for value in gains)),
            "contextual_validation_win_rate": (
                float(sum(value > 0.0 for value in gains) / len(gains)) if gains else None
            ),
            "mean_validation_log_score_gain": float(np.mean(gains)) if gains else None,
            "task_log_score_gains": gains,
        })
    return {
        "seed": seed,
        "train_size": train_size,
        "validation_size": validation_size,
        "score": "Gaussian validation log-score; contextual minus global mean, each with train-fitted context-dependent variance",
        "families": families,
        "selection_boundary": "Both mean candidates are selected on training data; validation labels are never used for fitting or selection.",
        "limitations": [
            "Synthetic sparse-affine tasks only.",
            "Gaussian score is misspecified under heavy-tailed noise.",
            "The variance split is a one-threshold training-only estimator, not an exhaustive heteroscedastic model.",
            "Positive validation score is predictive evidence, not proof of causal or true mechanism recovery.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=30)
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--validation-size", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=20261225)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.train_size, args.validation_size, args.seed), indent=2))
