"""Compare contextual mean discovery with explicit variance and smooth-transition nulls.

All model selection occurs on training data. Validation reports predictive Gaussian
log scores; independent test data reports both clean-function recovery and noisy
operational prediction. Task-level summaries prevent large tasks dominating results.
"""
from __future__ import annotations

import argparse
import json
from itertools import combinations
from math import log, sqrt

import numpy as np

from research.nra_event.contextual_sparse_affine import discover_contextual_sparse_affine_map
from research.nra_event.noisy_sparse_affine_discovery import discover_noisy_sparse_affine_map


def _sample_task(rng: np.random.Generator, family: str, n: int, noise: float):
    x = rng.normal(size=(n, 5))
    lower = 1.2 + 2.0 * x[:, 1] - 0.5 * x[:, 3]
    upper = -0.7 - 1.5 * x[:, 2] + 0.8 * x[:, 4]
    if family == "true_switch":
        mean_y = np.where(x[:, 0] <= 0.0, lower, upper)
        scale = np.full(n, noise)
    elif family == "variance_only":
        mean_y = lower
        scale = np.where(x[:, 0] <= 0.0, noise, max(noise * 12.0, 0.25))
    elif family == "gradual_transition":
        # A smooth blend, not a discrete regime boundary.
        weight = 0.5 * (1.0 + np.tanh(x[:, 0] / 0.35))
        mean_y = (1.0 - weight) * lower + weight * upper
        scale = np.full(n, noise)
    else:
        raise ValueError(f"unknown family: {family}")
    observed = mean_y + rng.normal(scale=scale, size=n)
    return x, mean_y, observed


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
            selected = np.where(mask, v0, v1)
            nll = float(np.sum(np.log(selected) + residual**2 / selected))
            bic = nll + 3.0 * log(n)
            if best is None or bic < best[0]:
                best = (bic, feature, threshold, v0, v1)
    return best


def _gaussian_log_score(y: np.ndarray, mu: np.ndarray, variance: np.ndarray) -> np.ndarray:
    variance = np.maximum(variance, 1e-12)
    return -0.5 * (np.log(2.0 * np.pi * variance) + (y - mu) ** 2 / variance)



def _weighted_global_predictions(
    x_train: np.ndarray, y_train: np.ndarray, x_eval: np.ndarray,
    variance_fit: tuple, max_features: int = 2,
) -> tuple[np.ndarray, tuple[int, ...]]:
    """Train-only heteroscedastic WLS with sparse-support selection."""
    _, feature, threshold, var_low, var_high = variance_fit
    variances = np.where(x_train[:, feature] <= threshold, var_low, var_high)
    weights = 1.0 / np.maximum(variances, 1e-12)
    best = None
    for size in range(max_features + 1):
        for support in combinations(range(x_train.shape[1]), size):
            design = np.column_stack((np.ones(len(x_train)), x_train[:, support]))
            root_w = np.sqrt(weights)
            coef, _, rank, _ = np.linalg.lstsq(
                design * root_w[:, None], y_train * root_w, rcond=None
            )
            if rank != design.shape[1]:
                continue
            residual = y_train - design @ coef
            objective = float(np.sum(weights * residual**2))
            criterion = objective + design.shape[1] * log(len(y_train))
            if best is None or criterion < best[0]:
                best = (criterion, support, coef)
    if best is None:
        raise ValueError("weighted sparse affine fit was underdetermined")
    eval_design = np.column_stack((np.ones(len(x_eval)), x_eval[:, best[1]]))
    return eval_design @ best[2], best[1]


def _summary(task_values: list[float], seed: int) -> dict:
    values = np.asarray(task_values, dtype=float)
    if not len(values):
        return {
            "tasks_evaluated": 0, "tasks_positive": 0, "mean_task_gain": None,
            "bootstrap_95_ci": None, "normal_lower_95": None,
        }
    rng = np.random.default_rng(seed)
    if len(values) > 1:
        draws = rng.choice(values, size=(4000, len(values)), replace=True).mean(axis=1)
        ci = [float(np.quantile(draws, 0.025)), float(np.quantile(draws, 0.975))]
        lower = float(values.mean() - 1.645 * values.std(ddof=1) / sqrt(len(values)))
    else:
        ci = None
        lower = None
    return {
        "tasks_evaluated": int(len(values)),
        "tasks_positive": int(np.sum(values > 0.0)),
        "mean_task_gain": float(values.mean()),
        "bootstrap_95_ci": ci,
        "normal_lower_95": lower,
    }


def run(tasks: int = 30, train_size: int = 500, validation_size: int = 2000,
        test_size: int = 2000, seed: int = 20261222) -> dict:
    if tasks < 2 or train_size < 60 or validation_size < 2 or test_size < 2:
        raise ValueError("need >=2 tasks, >=60 training samples and >=2 validation/test samples")
    rng = np.random.default_rng(seed)
    outputs = []
    for family_index, family in enumerate(("true_switch", "variance_only", "gradual_transition")):
        variance_vs_global = []
        contextual_vs_variance = []
        contextual_vs_wls_validation = []
        wls_vs_ols_clean_mae = []
        contextual_vs_wls_clean_mae = []
        contextual_vs_wls_noisy_test = []
        contextual_vs_global = []
        clean_mae_gain = []
        noisy_log_gain = []
        variance_features = []
        contextual_features = []
        global_abstained = 0
        variance_abstained = 0
        contextual_abstained = 0
        for _ in range(tasks):
            xt, _, yt = _sample_task(rng, family, train_size, 0.04)
            xv, _, yv = _sample_task(rng, family, validation_size, 0.04)
            xs, clean_test, ys = _sample_task(rng, family, test_size, 0.04)
            pairs = [(a, (b,)) for a, b in zip(xt, yt)]

            global_model = discover_noisy_sparse_affine_map(pairs, max_features=2)
            contextual = discover_contextual_sparse_affine_map(
                pairs, max_features=2, minimum_improvement_bic=6.0
            )
            if global_model is None:
                global_abstained += 1
                variance_abstained += 1
                contextual_abstained += 1
                continue

            mu0_train = _pred(global_model, xt)
            mu0_val = _pred(global_model, xv)
            mu0_test = _pred(global_model, xs)
            residual0 = yt - mu0_train
            global_var = max(float(np.mean(residual0 ** 2)), 1e-12)
            variance_fit = _variance_partition(xt, residual0)
            if variance_fit is None:
                variance_abstained += 1
            else:
                _, vf, vt, vv0, vv1 = variance_fit
                variance_features.append(vf)
                var_val = np.where(xv[:, vf] <= vt, vv0, vv1)
                var_test = np.where(xs[:, vf] <= vt, vv0, vv1)
                score_global = _gaussian_log_score(yv, mu0_val, np.full(len(yv), global_var))
                score_variance = _gaussian_log_score(yv, mu0_val, var_val)
                variance_vs_global.append(float(np.mean(score_variance - score_global)))
                mu_wls_val, wls_support = _weighted_global_predictions(xt, yt, xv, variance_fit)
                mu_wls_test, _ = _weighted_global_predictions(xt, yt, xs, variance_fit)
                score_wls_val = _gaussian_log_score(yv, mu_wls_val, var_val)
                wls_vs_ols_clean_mae.append(float(np.mean(np.abs(mu0_test - clean_test) -
                                                          np.abs(mu_wls_test - clean_test))))

            if contextual is None:
                contextual_abstained += 1
                continue

            mu1_train = _pred(contextual, xt)
            mu1_val = _pred(contextual, xv)
            mu1_test = _pred(contextual, xs)
            gate_train = xt[:, contextual.context_feature] <= contextual.threshold
            gate_val = xv[:, contextual.context_feature] <= contextual.threshold
            gate_test = xs[:, contextual.context_feature] <= contextual.threshold
            resid1 = yt - mu1_train
            var1_lo = max(float(np.mean(resid1[gate_train] ** 2)), 1e-12)
            var1_hi = max(float(np.mean(resid1[~gate_train] ** 2)), 1e-12)
            var_mean_val = np.where(gate_val, var1_lo, var1_hi)
            var_mean_test = np.where(gate_test, var1_lo, var1_hi)
            score_mean_variance = _gaussian_log_score(yv, mu1_val, var_mean_val)
            clean_mae_gain.append(float(np.mean(np.abs(mu0_test - clean_test) -
                                                np.abs(mu1_test - clean_test))))
            if variance_fit is not None:
                score_variance = _gaussian_log_score(yv, mu0_val, var_val)
                contextual_vs_variance.append(float(np.mean(score_mean_variance - score_variance)))
                contextual_vs_wls_validation.append(float(np.mean(score_mean_variance - score_wls_val)))
                contextual_vs_wls_clean_mae.append(float(np.mean(
                    np.abs(mu_wls_test - clean_test) - np.abs(mu1_test - clean_test)
                )))
                score_wls_test = _gaussian_log_score(ys, mu_wls_test, var_test)
                score_mean_test = _gaussian_log_score(ys, mu1_test, var_mean_test)
                contextual_vs_wls_noisy_test.append(float(np.mean(score_mean_test - score_wls_test)))
                contextual_vs_global.append(float(np.mean(
                    score_mean_variance - _gaussian_log_score(
                        yv, mu0_val, np.full(len(yv), global_var)
                    )
                )))
                score_var_test = _gaussian_log_score(ys, mu0_test, var_test)
                noisy_log_gain.append(float(np.mean(score_mean_test - score_var_test)))
            contextual_features.append(contextual.context_feature)

        outputs.append({
            "family": family,
            "tasks_requested": tasks,
            "global_model_abstained": global_abstained,
            "variance_model_abstained": variance_abstained,
            "contextual_mean_model_abstained": contextual_abstained,
            "variance_model_vs_global_validation": _summary(variance_vs_global, seed + family_index * 11 + 1),
            "contextual_mean_plus_variance_vs_variance_only_validation": _summary(
                contextual_vs_variance, seed + family_index * 11 + 2
            ),
            "contextual_mean_plus_variance_vs_wls_validation": _summary(
                contextual_vs_wls_validation, seed + family_index * 11 + 6
            ),
            "wls_vs_ols_clean_test_mae_gain": _summary(
                wls_vs_ols_clean_mae, seed + family_index * 11 + 7
            ),
            "contextual_vs_wls_clean_test_mae_gain": _summary(
                contextual_vs_wls_clean_mae, seed + family_index * 11 + 9
            ),
            "contextual_vs_wls_noisy_test_log_score_gain": _summary(
                contextual_vs_wls_noisy_test, seed + family_index * 11 + 8
            ),
            "contextual_mean_plus_variance_vs_global_validation": _summary(
                contextual_vs_global, seed + family_index * 11 + 3
            ),
            "contextual_vs_global_clean_test_mae_gain": _summary(
                clean_mae_gain, seed + family_index * 11 + 4
            ),
            "contextual_vs_variance_noisy_test_log_score_gain": _summary(
                noisy_log_gain, seed + family_index * 11 + 5
            ),
            "variance_selected_feature_0_count": int(sum(f == 0 for f in variance_features)),
            "variance_model_evaluated": len(variance_features),
            "contextual_selected_feature_0_count": int(sum(f == 0 for f in contextual_features)),
            "contextual_model_evaluated": len(contextual_features),
        })
    return {
        "seed": seed,
        "train_size": train_size,
        "validation_size": validation_size,
        "test_size": test_size,
        "families": outputs,
        "models": [
            "global sparse-affine conditional mean + global Gaussian variance",
            "global sparse-affine conditional mean + independently selected context-dependent variance",
            "variance-weighted sparse global mean + context-dependent variance",
            "context-gated sparse-affine conditional mean + gate-specific residual variances",
        ],
        "selection": "Mean and variance candidates are fitted on training data; validation and test samples are independently generated.",
        "limitations": [
            "Synthetic one-threshold sparse-affine and smooth-blend tasks only.",
            "Gaussian predictive scoring assumes a Gaussian observation model.",
            "WLS uses the training-only variance split and weighted sparse-support selection; no validation or test labels enter fitting.",
            "Task-level bootstrap intervals quantify sampled tasks, not all possible systems.",
            "Clean-function MAE measures mechanism recovery; noisy test log score measures operational prediction.",
            "No physical sensor, energy, hardware, or transformer comparison.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=30)
    parser.add_argument("--train-size", type=int, default=500)
    parser.add_argument("--validation-size", type=int, default=2000)
    parser.add_argument("--test-size", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=20261222)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.train_size, args.validation_size, args.test_size, args.seed), indent=2))
