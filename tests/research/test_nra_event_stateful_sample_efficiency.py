from research.nra_event.benchmark_stateful_sample_efficiency import run


def test_sample_efficiency_defaults_to_fair_same_horizon():
    result = run(tasks=1, budgets=(1,), train_length=4, test_sequences=3)
    config = result["configuration"]
    assert config["heldout_sequence_length"] == config["train_episode_length"]
    assert config["evaluation_regime"] == "same_horizon"
    assert "generator labels used only for scoring" in config["oracle_role"]


def test_longer_horizon_is_explicitly_labelled_extrapolation():
    result = run(
        tasks=1,
        budgets=(1,),
        train_length=4,
        test_sequences=3,
        test_length=7,
    )
    config = result["configuration"]
    assert config["evaluation_regime"] == "extrapolation"
    assert config["heldout_sequence_length"] > config["train_episode_length"]


def test_shorter_horizon_is_labelled_separately():
    result = run(
        tasks=1,
        budgets=(1,),
        train_length=5,
        test_sequences=3,
        test_length=3,
    )
    assert result["configuration"]["evaluation_regime"] == "shorter_horizon"


def test_invalid_benchmark_configuration_is_rejected():
    import pytest

    with pytest.raises(ValueError):
        run(tasks=0)
    with pytest.raises(ValueError):
        run(tasks=1, budgets=(0,))
    with pytest.raises(ValueError):
        run(tasks=1, test_length=0)
