import pytest

from research.nra_event.benchmark_g1_global_abstention_diagnostic import run


def test_paired_abstention_diagnostic_keeps_true_and_null_families():
    result = run(seeds=(20271201, 20271202), tasks_per_family=1)
    assert len(result["per_family"]) == 7
    true_switch = result["per_family"][0]
    assert true_switch["family"] == "true_switch"
    assert true_switch["strict"]["proposed"] <= 2
    assert true_switch["permissive_global"]["proposed"] <= 2
    assert all(row["is_null_control"] for row in result["per_family"][1:])
    assert result["protocol"]["only_changed_parameter"].startswith(
        "allow_ambiguous_global_baseline"
    )


def test_paired_abstention_diagnostic_supports_single_seed_shards():
    result = run(seeds=(20271201,), tasks_per_family=1)
    assert result["protocol"]["seeds"] == [20271201]
    assert len(result["per_seed"]) == 7
    assert all(row["seed"] == 20271201 for row in result["per_seed"])


def test_paired_diagnostic_rejects_boolean_and_duplicate_configuration():
    with pytest.raises(ValueError, match="unique integers"):
        run(seeds=(True,), tasks_per_family=1)
    with pytest.raises(ValueError, match="unique integers"):
        run(seeds=(1, 1), tasks_per_family=1)
    with pytest.raises(ValueError, match="positive integer"):
        run(seeds=(1,), tasks_per_family=True)
    with pytest.raises(ValueError, match="positive integer"):
        run(seeds=(1,), tasks_per_family=0)
