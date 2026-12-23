import numpy as np

from research.nra_event.intervention_policy_learning import (
    _intervention_sample, _observational_sample, _fit_arm_models, _policy_regret, run,
)


def test_intervention_randomizes_server_assignment_independently_of_latent_difficulty():
    rng = np.random.default_rng(42)
    x, z, arm, _ = _intervention_sample(rng, 30000)
    assert abs(float(np.corrcoef(x, arm)[0, 1])) < 0.02
    assert abs(float(np.corrcoef(z, arm)[0, 1])) < 0.02


def test_observational_assignment_is_selection_biased():
    rng = np.random.default_rng(43)
    x, z, arm, _ = _observational_sample(rng, 30000)
    assert float(np.corrcoef(z, arm)[0, 1]) > 0.5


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


def test_cli_writes_parseable_json_artifact(tmp_path):
    import json
    import subprocess
    import sys

    output = tmp_path / "policy-audit.json"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "research.nra_event.intervention_policy_learning",
            "--seeds", "123", "124",
            "--intervention-sizes", "100",
            "--observational-size", "100",
            "--test-size", "100",
            "--bootstrap-replicates", "1000",
            "--output", str(output),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    rendered = output.read_text(encoding="utf-8")
    assert rendered.endswith("\n")
    assert json.loads(rendered)["protocol"]["seeds"] == [123, 124]
