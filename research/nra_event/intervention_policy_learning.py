"""Intervention-supported policy learning under assignment confounding.

Domain: dispatching jobs to one of two service systems. The learner observes
job size and the assigned server's service time, but not latent job difficulty.
Historical dispatch is confounded by latent difficulty; randomized assignment
identifies each server's conditional expected cost curve.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from research.nra_event.g4_shared_estimator import fit_linear_with_intercept

SEEDS = tuple(range(20270151, 20270181))
INTERVENTION_SIZES = (250, 1000, 4000)
OBSERVATIONAL_SIZE = 4000
TEST_SIZE = 5000
BOOTSTRAP_REPLICATES = 10000


def _potential_costs(x: np.ndarray, z: np.ndarray, noise_a=None, noise_b=None):
    noise_a = 0.0 if noise_a is None else noise_a
    noise_b = 0.0 if noise_b is None else noise_b
    cost_a = 1.0 + 1.4 * x + 2.2 * z + noise_a
    cost_b = 2.0 + 0.6 * x + 0.8 * z + noise_b
    return cost_a, cost_b


def _observational_sample(rng: np.random.Generator, n: int):
    x = rng.uniform(0.0, 2.0, n)
    z = rng.normal(0.0, 1.0, n)
    # Historical dispatch preferentially sends high latent-difficulty jobs to A.
    assigned_a = (z + 0.30 * x > 0.0).astype(np.int64)
    noise_a = rng.normal(0.0, 0.15, n)
    noise_b = rng.normal(0.0, 0.15, n)
    cost_a, cost_b = _potential_costs(x, z, noise_a, noise_b)
    observed = np.where(assigned_a == 1, cost_a, cost_b)
    return x, z, assigned_a, observed


def _intervention_sample(rng: np.random.Generator, n: int):
    x = rng.uniform(0.0, 2.0, n)
    z = rng.normal(0.0, 1.0, n)
    # Server assignment is randomized independently of latent difficulty.
    assigned_a = rng.integers(0, 2, n, dtype=np.int64)
    noise_a = rng.normal(0.0, 0.15, n)
    noise_b = rng.normal(0.0, 0.15, n)
    cost_a, cost_b = _potential_costs(x, z, noise_a, noise_b)
    observed = np.where(assigned_a == 1, cost_a, cost_b)
    return x, z, assigned_a, observed


def _fit_arm_models(x, arm, observed):
    models = []
    for arm_value in (0, 1):
        mask = arm == arm_value
        if int(mask.sum()) < 3:
            raise ValueError("each server needs at least three observed assignments")
        feature_coef, intercept = fit_linear_with_intercept(
            x[mask].reshape(-1, 1), observed[mask]
        )
        # Preserve the domain's [intercept, slope] representation.
        models.append(np.asarray([intercept, feature_coef[0]], dtype=np.float64))
    # models[0] is server B; models[1] is server A.
    return models[1], models[0]


def _policy_regret(model_a, model_b, test_x):
    design = np.column_stack((np.ones(len(test_x)), test_x))
    predicted_a = design @ model_a
    predicted_b = design @ model_b
    choose_a = predicted_a <= predicted_b
    true_a = 1.0 + 1.4 * test_x
    true_b = 2.0 + 0.6 * test_x
    chosen = np.where(choose_a, true_a, true_b)
    oracle = np.minimum(true_a, true_b)
    regret = float(np.mean(chosen - oracle))
    oracle_policy = true_a <= true_b
    accuracy = float(np.mean(choose_a == oracle_policy))
    return regret, accuracy


def _bootstrap_ci(values, seed: int, replicates: int):
    rng = np.random.default_rng(seed)
    array = np.asarray(values, dtype=np.float64)
    draws = rng.integers(0, len(array), size=(replicates, len(array)))
    means = array[draws].mean(axis=1)
    low, high = np.quantile(means, [0.025, 0.975])
    return [float(low), float(high)]


def run(
    seeds=SEEDS,
    intervention_sizes=INTERVENTION_SIZES,
    observational_size=OBSERVATIONAL_SIZE,
    test_size=TEST_SIZE,
    bootstrap_replicates=BOOTSTRAP_REPLICATES,
):
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be non-empty and unique")
    if any(n < 20 for n in intervention_sizes) or observational_size < max(intervention_sizes):
        raise ValueError("sample sizes must be >=20 and observational_size must cover all matched sizes")
    if test_size < 100 or bootstrap_replicates < 1000:
        raise ValueError("test_size >=100 and bootstrap_replicates >=1000 required")

    per_seed = []
    for seed in seeds:
        seed_rows = {}
        for n in intervention_sizes:
            obs_rng = np.random.default_rng(seed * 11 + n + 1)
            int_rng = np.random.default_rng(seed * 13 + n + 7)
            test_rng = np.random.default_rng(seed * 17 + n + 13)
            obs_x, obs_z, obs_arm, obs_y = _observational_sample(obs_rng, n)
            int_x, int_z, int_arm, int_y = _intervention_sample(int_rng, n)
            test_x = test_rng.uniform(0.0, 2.0, test_size)

            obs_models = _fit_arm_models(obs_x, obs_arm, obs_y)
            int_models = _fit_arm_models(int_x, int_arm, int_y)
            obs_regret, obs_accuracy = _policy_regret(*obs_models, test_x)
            int_regret, int_accuracy = _policy_regret(*int_models, test_x)
            reduction = (
                (obs_regret - int_regret) / obs_regret
                if obs_regret > 0 else 0.0
            )
            seed_rows[str(n)] = {
                "observational_regret": obs_regret,
                "intervention_regret": int_regret,
                "relative_regret_reduction": reduction,
                "observational_policy_accuracy": obs_accuracy,
                "intervention_policy_accuracy": int_accuracy,
                "observational_arm_counts": {
                    "server_b": int((obs_arm == 0).sum()),
                    "server_a": int((obs_arm == 1).sum()),
                },
                "intervention_arm_counts": {
                    "server_b": int((int_arm == 0).sum()),
                    "server_a": int((int_arm == 1).sum()),
                },
            }
        per_seed.append({"seed": seed, "conditions": seed_rows})

    summary = {}
    for n in intervention_sizes:
        values = [row["conditions"][str(n)]["relative_regret_reduction"] for row in per_seed]
        obs_regrets = [row["conditions"][str(n)]["observational_regret"] for row in per_seed]
        int_regrets = [row["conditions"][str(n)]["intervention_regret"] for row in per_seed]
        accuracy = [row["conditions"][str(n)]["intervention_policy_accuracy"] for row in per_seed]
        summary[str(n)] = {
            "mean_relative_regret_reduction": float(np.mean(values)),
            "seed_bootstrap_95_ci": _bootstrap_ci(values, 20261223 + n, bootstrap_replicates),
            "mean_observational_regret": float(np.mean(obs_regrets)),
            "mean_intervention_regret": float(np.mean(int_regrets)),
            "mean_intervention_policy_accuracy": float(np.mean(accuracy)),
            "positive_improvement_seeds": int(sum(value > 0 for value in values)),
        }

    return {
        "protocol": {
            "domain": "two-server job dispatch / contextual treatment-policy learning",
            "seeds": list(seeds),
            "intervention_sizes": list(intervention_sizes),
            "observational_size_parameter_role": "upper bound; each matched observational baseline uses the same row count as its intervention condition",
            "maximum_observational_sample_size": observational_size,
            "matched_observational_training_size_per_condition": {str(n): n for n in intervention_sizes},
            "test_size": test_size,
            "bootstrap_replicates": bootstrap_replicates,
            "bootstrap_unit": "independent seed",
            "job_size_distribution": "Uniform(0,2)",
            "latent_difficulty_distribution": "Normal(0,1)",
            "historical_assignment": "server A iff latent_difficulty + 0.30*job_size > 0",
            "intervention_assignment": "Bernoulli(0.5), independent of job_size and latent_difficulty",
            "server_a_expected_cost": "1.0 + 1.4*x",
            "server_b_expected_cost": "2.0 + 0.6*x",
            "policy_input": "job_size only; latent difficulty is unobserved",
            "primary_metric": "relative reduction in held-out expected policy regret",
            "acceptance_floor": "positive seed-bootstrap lower 95% CI at each declared sample size",
        },
        "summary": summary,
        "per_seed": per_seed,
        "scope_warning": (
            "Synthetic dispatch policy benchmark. It tests intervention-supported "
            "policy learning under selection bias, not a deployed scheduling system, "
            "general causal discovery, or an additional proof of NRA-wide transfer."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=list(SEEDS))
    parser.add_argument("--intervention-sizes", type=int, nargs="+", default=list(INTERVENTION_SIZES))
    parser.add_argument("--observational-size", type=int, default=OBSERVATIONAL_SIZE)
    parser.add_argument("--test-size", type=int, default=TEST_SIZE)
    parser.add_argument("--bootstrap-replicates", type=int, default=BOOTSTRAP_REPLICATES)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    payload = run(args.seeds, args.intervention_sizes, args.observational_size, args.test_size, args.bootstrap_replicates)
    rendered = json.dumps(payload, indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
