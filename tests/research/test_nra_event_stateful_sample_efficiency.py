import random

from research.nra_event.benchmark_stateful_sample_efficiency import (
    _modular_machine,
    _random_mealy_machine,
    _task_random_streams,
    run,
)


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



def test_generated_machines_are_reachable_and_minimized():
    for generator in (_modular_machine, _random_mealy_machine):
        machine = generator(random.Random(7123))
        assert machine.nominal_states >= machine.reachable_states
        assert machine.reachable_states == machine.minimal_states
        assert len(machine.transitions) == len(machine.outputs)
        assert all(len(row) == 2 for row in machine.transitions)
        assert all(len(row) == 2 for row in machine.outputs)

        reachable = {0}
        frontier = [0]
        for state in frontier:
            for target in machine.transitions[state]:
                if target not in reachable:
                    reachable.add(target)
                    frontier.append(target)
        assert reachable == set(range(machine.minimal_states))


def test_minimized_machine_states_are_pairwise_distinguishable():
    machine = _random_mealy_machine(random.Random(991), states=7, alphabet=2)
    equivalent = {
        (first, second)
        for first in range(machine.minimal_states)
        for second in range(first + 1, machine.minimal_states)
    }
    changed = True
    while changed:
        changed = False
        for first, second in tuple(equivalent):
            for symbol in range(2):
                if machine.outputs[first][symbol] != machine.outputs[second][symbol]:
                    equivalent.remove((first, second))
                    changed = True
                    break
                a = machine.transitions[first][symbol]
                b = machine.transitions[second][symbol]
                pair = (min(a, b), max(a, b))
                if a != b and pair not in equivalent:
                    equivalent.remove((first, second))
                    changed = True
                    break
    assert not equivalent



def test_random_mealy_benchmark_exposes_requested_nominal_complexity():
    result = run(
        tasks=1,
        budgets=(1,),
        train_length=3,
        test_sequences=2,
        random_mealy_states=9,
    )
    rows = [row for row in result["summary"] if row["family"] == "random_mealy"]
    assert rows
    assert all(row["median_generator_nominal_states"] == 9 for row in rows)
    assert result["configuration"]["random_mealy_nominal_states"] == 9



def test_complexity_tiers_share_identical_episode_inputs():
    machine_rng_a, data_rng_a = _task_random_streams(123456)
    machine_rng_b, data_rng_b = _task_random_streams(123456)
    _random_mealy_machine(machine_rng_a, states=4)
    _random_mealy_machine(machine_rng_b, states=16)
    inputs_a = [tuple(data_rng_a.randrange(2) for _ in range(8)) for _ in range(12)]
    inputs_b = [tuple(data_rng_b.randrange(2) for _ in range(8)) for _ in range(12)]
    assert inputs_a == inputs_b



def test_benchmark_includes_independent_edsm_mealy_baseline():
    result = run(tasks=1, budgets=(1,), train_length=3, test_sequences=2)
    rows = [
        row for row in result["summary"]
        if row["learner"] == "edsm_mealy"
    ]
    assert len(rows) == 2
    assert all(row["valid_tasks"] == 1 for row in rows)
