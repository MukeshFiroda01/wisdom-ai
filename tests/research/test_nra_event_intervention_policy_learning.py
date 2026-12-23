import numpy as np

from research.nra_event.intervention_policy_learning import (
    _intervention_sample, _observational_sample, _fit_arm_models, _policy_regret, run,
)


def test_intervention_randomizes_server_assignment_independently_of_latent_difficulty():
    rng = np.random.default_rng(42)
    x, arm, _ = _intervention_sample(rng, 30000)
    # x is returned; assignment must not systematically depend on job size.
    assert abs(float(np.corrcoef(x, arm)[0, 1])) < 0.02


def test_observational_assignment_is_selection_biased():
    rng = np.random.default_rng(43)
    x, arm, _ = _observational_sample(rng, 30000)
    assert abs(float(np.corrcoef(x, arm)[0, 1])) > 0.05


def test_randomized_fit_improves_dispatch_policy_regret():
    result = run(
        seeds=tuple(range(100, 120)),
        intervention_sizes=(4000,),
        observational_size=4000,
        test_size=5000,
        bootstrap_replicates=1000,
    )
    row = result["summary"]["4000"]
    assert row["mean_relative_regret_reduction"] > 0.20
    assert row["positive_improvement_seeds"] >= 18


def test_policy_regret_is_nonnegative_for_oracle_policy():
    x = np.linspace(0, 2, 1000)
    # True expected cost curves cross at x=1.25.
    model_a = np.array([1.0, 1.4])
    model_b = np.array([2.0, 0.6])
    regret, accuracy = _policy_regret(model_a, model_b, x)
    assert regret == 0.0
    assert accuracy == 1.0
