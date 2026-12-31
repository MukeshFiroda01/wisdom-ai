import pytest

from research.nra_event import benchmark_contextual_global_baseline_sensitivity as sensitivity
from types import SimpleNamespace


def _candidate():
    rule = lambda features, coefficients: SimpleNamespace(
        features=features, coefficients=coefficients
    )
    return SimpleNamespace(
        lower=SimpleNamespace(outputs=(rule((1, 3), (1.2, 2.0, -0.5)),)),
        upper=SimpleNamespace(outputs=(rule((2, 4), (-0.7, -1.5, 0.8)),)),
        context_feature=0,
        threshold=0.0,
    )


def test_sensitivity_compares_identical_examples_without_changing_strict_rule(monkeypatch):
    seen = []
    sample_x = [[float(i), 0.0] for i in range(80)]
    sample_y = [float(i % 7) for i in range(80)]

    def fake_sample(rng, family, n, noise):
        assert family == "true_switch"
        assert n == 80
        return sample_x, sample_y

    def fake_discover(examples, **kwargs):
        seen.append((examples, kwargs["allow_ambiguous_global_baseline"]))
        return _candidate(), "accepted", object()

    monkeypatch.setattr(sensitivity, "_sample", fake_sample)
    monkeypatch.setattr(
        sensitivity,
        "_discover_contextual_sparse_affine_map_with_global_model",
        fake_discover,
    )

    result = sensitivity.run(seed=20261231, tasks=1, train_size=80)

    assert len(seen) == 2
    assert seen[0][0] == seen[1][0]
    assert seen[0][1] is False
    assert seen[1][1] is True
    assert result["modes"]["strict"]["exact"] == 1
    assert result["modes"]["minimum_bic_global_baseline"]["exact"] == 1
    assert result["protocol"]["strict_rule_unchanged"] is True
    assert result["protocol"]["diagnostic_is_not_gate_evidence"] is True


def test_sensitivity_counts_abstentions_separately(monkeypatch):
    def fake_sample(rng, family, n, noise):
        return [[float(i), 0.0] for i in range(n)], [float(i % 5) for i in range(n)]

    def fake_discover(examples, **kwargs):
        return None, "ambiguous_global_support", object()

    monkeypatch.setattr(sensitivity, "_sample", fake_sample)
    monkeypatch.setattr(
        sensitivity,
        "_discover_contextual_sparse_affine_map_with_global_model",
        fake_discover,
    )

    result = sensitivity.run(seed=20261231, tasks=2, train_size=80)
    for mode in result["modes"].values():
        assert mode["exact"] == 0
        assert mode["candidate"] == 0
        assert mode["abstentions"] == {"ambiguous_global_support": 2}


def test_sensitivity_rejects_invalid_task_count():
    import pytest

    with pytest.raises(ValueError):
        sensitivity.run(seed=20261231, tasks=0, train_size=80)


def _aggregate_payload(seed):
    return {
        "protocol": {
            "seed": seed, "tasks_requested": 20,
            "paired_same_generated_examples": True,
            "strict_rule_unchanged": True,
            "diagnostic_is_not_gate_evidence": True,
        },
        "modes": {
            "strict": {"exact": 18, "candidate": 19, "abstentions": {"ambiguous": 1}},
            "minimum_bic_global_baseline": {"exact": 19, "candidate": 20, "abstentions": {}},
        },
        "paired_outcomes": {
            "strict_only_exact": 0, "diagnostic_only_exact": 1,
            "both_exact": 18, "neither_exact": 1,
        },
    }


def test_sensitivity_aggregator_requires_complete_seed_coverage(tmp_path):
    import json
    import pytest
    from research.nra_event.aggregate_contextual_global_baseline_sensitivity import aggregate

    path = tmp_path / "one.json"
    path.write_text(json.dumps(_aggregate_payload(20261231)))
    with pytest.raises(ValueError, match="seed coverage mismatch"):
        aggregate([path])


def test_sensitivity_aggregator_reports_paired_seed_bootstrap(tmp_path):
    import json
    from research.nra_event.aggregate_contextual_global_baseline_sensitivity import (
        SEEDS, aggregate,
    )

    paths = []
    for seed in SEEDS:
        path = tmp_path / f"{seed}.json"
        path.write_text(json.dumps(_aggregate_payload(seed)))
        paths.append(path)
    result = aggregate(paths, replicates=1000)
    assert result["seed_count"] == 30
    assert result["task_count"] == 600
    assert result["modes"]["strict"]["exact"] == 540
    assert result["modes"]["minimum_bic_global_baseline"]["exact"] == 570
    assert result["paired_outcomes"]["diagnostic_only_exact"] == 30
    assert abs(result["diagnostic_minus_strict_exact_recovery_rate"] - 0.05) < 1e-12
    assert result["gate_pass_claimed"] is False


def test_null_sensitivity_pairs_validation_and_exposes_diagnostic_false_accept(monkeypatch):
    from research.nra_event import benchmark_contextual_global_baseline_null_sensitivity as audit

    seen_examples = []
    seen_validation = []
    x = [[float(i), 0.0] for i in range(80)]
    y = [float(i % 3) for i in range(80)]
    xv = [[float(i), 1.0] for i in range(90)]
    yv = [float(i % 2) for i in range(90)]

    def fake_sample(rng, family, n, noise):
        assert family == "homoskedastic_correlated"
        return (x, y) if n == 80 else (xv, yv)

    def fake_discover(examples, **kwargs):
        seen_examples.append((examples, kwargs["allow_ambiguous_global_baseline"]))
        if kwargs["allow_ambiguous_global_baseline"]:
            return object(), "accepted", object()
        return None, "global_fit_failed", None

    def fake_verify(global_model, candidate, vx, vy, **kwargs):
        seen_validation.append((vx, vy))
        return {"p_value": 0.001}

    monkeypatch.setattr(audit, "_sample", fake_sample)
    monkeypatch.setattr(audit, "_discover_contextual_sparse_affine_map_with_global_model", fake_discover)
    monkeypatch.setattr(audit, "verify_contextual_mean_change", fake_verify)

    result = audit.run(
        seed=20261231, tasks_per_family=1, train_size=80, validation_size=90,
        families=("homoskedastic_correlated",),
    )
    modes = result["results"][0]["modes"]
    assert seen_examples[0][0] == seen_examples[1][0]
    assert seen_examples[0][1] is False and seen_examples[1][1] is True
    assert seen_validation == [(xv, yv)]
    assert modes["strict"]["abstained"] == 1
    assert modes["strict"]["accepted"] == 0
    assert modes["minimum_bic_global_baseline"]["accepted"] == 1
    assert result["results"][0]["is_null_control"] is True


def test_null_sensitivity_counts_unavailable_verifier_results(monkeypatch):
    from research.nra_event import benchmark_contextual_global_baseline_null_sensitivity as audit

    monkeypatch.setattr(
        audit, "_sample",
        lambda rng, family, n, noise: ([[float(i), 0.0] for i in range(n)], [float(i % 2) for i in range(n)]),
    )
    monkeypatch.setattr(
        audit, "_discover_contextual_sparse_affine_map_with_global_model",
        lambda examples, **kwargs: (object(), "accepted", object()),
    )
    monkeypatch.setattr(
        audit, "verify_contextual_mean_change",
        lambda *args, **kwargs: {"p_value": None},
    )
    result = audit.run(
        seed=20261231, tasks_per_family=1, train_size=80, validation_size=80,
        families=("homoskedastic_correlated",),
    )
    for mode in result["results"][0]["modes"].values():
        assert mode["proposed"] == 1
        assert mode["unavailable"] == 1
        assert mode["tested"] == 0
        assert mode["accepted"] == 0


def test_null_sensitivity_aggregator_requires_all_seeds_and_families(tmp_path):
    import json
    import pytest
    from research.nra_event.aggregate_contextual_global_baseline_null_sensitivity import (
        SEEDS, aggregate,
    )
    from research.nra_event.benchmark_contextual_alternative_nulls import FAMILIES

    payload = {
        "protocol": {
            "seed": SEEDS[0], "tasks_per_family": 20,
            "paired_training_and_validation_samples": True,
            "independent_validation_only": True,
            "strict_rule_unchanged": True,
            "diagnostic_is_not_gate_evidence": True,
        },
        "results": [
            {
                "family": family, "is_null_control": family != "true_switch",
                "modes": {
                    mode: {
                        "requested": 20, "proposed": 18, "abstained": 2,
                        "tested": 17, "unavailable": 1, "accepted": 1,
                    }
                    for mode in ("strict", "minimum_bic_global_baseline")
                },
            }
            for family in FAMILIES
        ],
    }
    path = tmp_path / "partial.json"
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="seed coverage mismatch"):
        aggregate([path])


def test_null_sensitivity_aggregator_computes_seed_clustered_rates(tmp_path):
    import json
    from research.nra_event.aggregate_contextual_global_baseline_null_sensitivity import (
        SEEDS, aggregate,
    )
    from research.nra_event.benchmark_contextual_alternative_nulls import FAMILIES

    paths = []
    for seed in SEEDS:
        payload = {
            "protocol": {
                "seed": seed, "tasks_per_family": 20,
                "paired_training_and_validation_samples": True,
                "independent_validation_only": True,
                "strict_rule_unchanged": True,
                "diagnostic_is_not_gate_evidence": True,
            },
            "results": [
                {
                    "family": family, "is_null_control": family != "true_switch",
                    "modes": {
                        "strict": {
                            "requested": 20, "proposed": 18, "abstained": 2,
                            "tested": 18, "unavailable": 0, "accepted": 0,
                        },
                        "minimum_bic_global_baseline": {
                            "requested": 20, "proposed": 20, "abstained": 0,
                            "tested": 20, "unavailable": 0, "accepted": 1,
                        },
                    },
                }
                for family in FAMILIES
            ],
        }
        path = tmp_path / f"{seed}.json"
        path.write_text(json.dumps(payload))
        paths.append(path)
    result = aggregate(paths, replicates=1000)
    family = result["families"]["homoskedastic_correlated"]
    assert result["seed_count"] == 30
    assert family["strict"]["counts"]["accepted"] == 0
    assert family["minimum_bic_global_baseline"]["counts"]["accepted"] == 30
    assert family["diagnostic_minus_strict_verifier_acceptance_rate"] == pytest.approx(0.05, abs=1e-12)
    assert result["gate_pass_claimed"] is False
