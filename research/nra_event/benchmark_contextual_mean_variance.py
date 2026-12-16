"""Compare mean-switch discovery against an explicit variance-switch null.

All model selection is performed on training data. Validation compares Gaussian
predictive log scores on fresh data. This is a diagnostic benchmark, not a
claim that Gaussian noise is universally appropriate.
"""
from __future__ import annotations

import argparse
import json
from math import log, sqrt
from statistics import mean
from typing import Sequence

import numpy as np

from research.nra_event.benchmark_contextual_validation import _make_task
from research.nra_event.contextual_sparse_affine import discover_contextual_sparse_affine_map
from research.nra_event.noisy_sparse_affine_discovery import discover_noisy_sparse_affine_map


def _pred(model, x: np.ndarray) -> np.ndarray:
    return np.asarray([model.apply(row)[0] for row in x], dtype=float)


def _variance_partition(x: np.ndarray, residual: np.ndarray, min_region: int = 20):
    """Find a one-threshold variance split using training residual likelihood."""
    n = len(residual)
    best = None
    for feature in range(x.shape[1]):
        values = np.unique(x[:, feature])
        for left, right in zip(values[:-1], values[1:]):
            threshold = float((left + right) / 2.0)
            mask = x[:, feature] <= threshold
            if int(mask.sum()) < min_region or int((~mask).sum()) < min_region:
                continue
            v0 = max(float(np.mean(residual[mask] ** 2)), 1e-12)
            v1 = max(float(np.mean(residual[~mask] ** 2)), 1e-12)
            nll = float(np.sum(np.log(np.where(mask, v0, v1)) + residual**2 / np.where(mask, v0, v1)))
            bic = nll + 3.0 * log(n)  # two variances + one threshold
            if best is None or bic < best[0]:
                best = (bic, feature, threshold, v0, v1)
    return best


def _gaussian_log_score(y: np.ndarray, mu: np.ndarray, variance: np.ndarray) -> np.ndarray:
    variance = np.maximum(variance, 1e-12)
    return -0.5 * (np.log(2.0 * np.pi * variance) + (y - mu) ** 2 / variance)


def _lower_bound(values: np.ndarray) -> float:
    return float(np.mean(values) - 1.96 * np.std(values, ddof=1) / sqrt(len(values)))


def run(tasks: int = 30, train_size: int = 500, validation_size: int = 2000,
        seed: int = 20261222) -> dict:
    if tasks < 2 or train_size < 60 or validation_size < 2:
        raise ValueError("need >=2 tasks, >=60 training samples and >=2 validation samples")
    rng = np.random.default_rng(seed)
    outputs = []
    for family in ("true_switch", "variance_only"):
        rows = []
        abstained = 0
        for _ in range(tasks):
            xt, _, yt = _make_task(rng, family, train_size, 0.04)
            xv, _, yv = _make_task(rng, family, validation_size, 0.04)
            pairs = [(a, (b,)) for a, b in zip(xt, yt)]
            global_model = discover_noisy_sparse_affine_map(pairs, max_features=2)
            contextual = discover_contextual_sparse_affine_map(
                pairs, max_features=2, minimum_improvement_bic=6.0
            )
            if global_model is None:
                abstained += 1
                continue
            mu0_train = _pred(global_model, xt)
            mu0_val = _pred(global_model, xv)
            residual0 = yt - mu0_train
            global_var = max(float(np.mean(residual0**2)), 1e-12)
            variance_fit = _variance_partition(xt, residual0)
            if variance_fit is None:
                abstained += 1
                continue
            _, vf, vt, vv0, vv1 = variance_fit
            var_val = np.where(xv[:, vf] <= vt, vv0, vv1)
            score_global = _gaussian_log_score(yv, mu0_val, np.full(len(yv), global_var))
            score_variance = _gaussian_log_score(yv, mu0_val, var_val)
            if contextual is None:
                abstained += 1
                continue
            mu1_train = _pred(contextual, xt)
            mu1_val = _pred(contextual, xv)
            gate_train = xt[:, contextual.context_feature] <= contextual.threshold
            gate_val = xv[:, contextual.context_feature] <= contextual.threshold
            resid1 = yt - mu1_train
            var1_lo = max(float(np.mean(resid1[gate_train]**2)), 1e-12)
            var1_hi = max(float(np.mean(resid1[~gate_train]**2)), 1e-12)
            var_mean_val = np.where(gate_val, var1_lo, var1_hi)
            score_mean_variance = _gaussian_log_score(yv, mu1_val, var_mean_val)
            rows.append({
                "variance_minus_global": score_variance - score_global,
                "mean_variance_minus_variance": score_mean_variance - score_variance,
                "mean_variance_minus_global": score_mean_variance - score_global,
                "variance_feature_correct": vf == 0,
                "mean_gate_correct": contextual.context_feature == 0,
            })
        def summarize(key: str):
            pooled = np.concatenate([r[key] for r in rows]) if rows else np.asarray([])
            task_means = np.asarray([float(np.mean(r[key])) for r in rows])
            return {
                "mean_per_example_log_score_gain": float(np.mean(pooled)) if len(pooled) else None,
                "mean_task_gain": float(np.mean(task_means)) if len(task_means) else None,
                "task_level_lower_95": _lower_bound(task_means) if len(task_means) > 1 else None,
                "tasks_positive": int(np.sum(task_means > 0)),
                "tasks_evaluated": len(task_means),
            }
        outputs.append({
            "family": family,
            "tasks_requested": tasks,
            "tasks_evaluated": len(rows),
            "tasks_abstained": abstained,
            "variance_model_vs_global": summarize("variance_minus_global"),
            "mean_plus_variance_vs_variance_only": summarize("mean_variance_minus_variance"),
            "mean_plus_variance_vs_global": summarize("mean_variance_minus_global"),
            "variance_threshold_feature_0_count": sum(r["variance_feature_correct"] for r in rows),
            "mean_threshold_feature_0_count": sum(r["mean_gate_correct"] for r in rows),
        })
    return {
        "seed": seed,
        "train_size": train_size,
        "validation_size": validation_size,
        "families": outputs,
        "models": [
            "global sparse-affine conditional mean + one global Gaussian variance",
            "global sparse-affine conditional mean + independently selected context-dependent variance",
            "context-gated sparse-affine conditional mean + regime-specific residual variances",
        ],
        "selection": "All mean and variance mechanisms are selected on training data only; validation is fresh.",
        "limitations": [
            "Synthetic one-threshold tasks and Gaussian predictive scoring.",
            "Threshold search is over observed coordinates, not latent context.",
            "This benchmark diagnoses the current false-discovery mechanism; it does not establish general intelligence or transformer replacement.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=30)
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--validation-size", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=20261222)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.train_size, args.validation_size, args.seed), indent=2))
