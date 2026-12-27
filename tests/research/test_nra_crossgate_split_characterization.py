"""Cross-gate characterization of dataset split guarantees."""
from __future__ import annotations

import random

import pytest

from research.nra_event.benchmark_shared_mechanism_discovery import (
    MOTIFS,
    TAILS,
    _task_examples,
    _task_grid,
)
from research.nra_event.benchmark_active_version_space import _inputs as query_inputs
from research.nra_event.benchmark_stateful_sample_efficiency import (
    _task_random_streams,
)
from research.nra_event.sequence_split import sample_disjoint_sequences


def test_g2_training_and_heldout_examples_are_unique_and_disjoint():
    training, heldout = _task_examples(
        MOTIFS[0] + (TAILS[0],), seed=20261223, train_count=6
    )
    train_x = [x for x, _ in training]
    heldout_x = [x for x, _ in heldout]

    assert len(train_x) == len(set(train_x))
    assert len(heldout_x) == len(set(heldout_x))
    assert set(train_x).isdisjoint(heldout_x)


def test_g2_pairing_holdout_keeps_each_known_component_in_training():
    training, heldout = _task_grid()

    assert len(training) == 12
    assert len(heldout) == 6
    assert set(training).isdisjoint(heldout)
    assert {i for i, _ in training} == set(range(len(MOTIFS)))
    assert {j for _, j in training} == set(range(len(TAILS)))


def test_g5_query_generator_returns_unique_inputs_before_pool_slicing():
    pool = query_inputs(random.Random(20261223), 4 + 40 + 16 + 100)

    assert len(pool) == len(set(pool))
    train = set(pool[:4])
    query = set(pool[4:44])
    probes = set(pool[44:60])
    heldout = set(pool[60:])

    assert train.isdisjoint(query)
    assert train.isdisjoint(probes)
    assert train.isdisjoint(heldout)
    assert query.isdisjoint(probes)
    assert query.isdisjoint(heldout)
    assert probes.isdisjoint(heldout)


def test_g6_current_iid_protocol_can_repeat_training_sequences_in_test():
    """Characterize overlap; current benchmark samples with replacement."""
    _, data_rng = _task_random_streams(1)
    training = {
        tuple(data_rng.randrange(2) for _ in range(8))
        for _ in range(32)
    }
    heldout = [
        tuple(data_rng.randrange(2) for _ in range(8))
        for _ in range(100)
    ]

    overlap = training.intersection(heldout)
    assert len(overlap) > 0


def test_strict_g6_split_helper_guarantees_unique_disjoint_sequences():
    training, heldout = sample_disjoint_sequences(
        random.Random(20261223),
        train_count=32,
        test_count=100,
        sequence_length=8,
        alphabet_size=2,
    )

    assert len(training) == 32
    assert len(heldout) == 100
    assert len(training) == len(set(training))
    assert len(heldout) == len(set(heldout))
    assert set(training).isdisjoint(heldout)


def test_strict_g6_split_rejects_impossible_unique_sample_request():
    with pytest.raises(ValueError, match="cannot draw"):
        sample_disjoint_sequences(
            random.Random(1),
            train_count=3,
            test_count=2,
            sequence_length=2,
            alphabet_size=2,
        )


def test_g3_nine_operator_primitives_have_distinct_finite_probe_signatures():
    """Catch accidental aliases in the declared bounded DSL vocabulary."""
    from research.nra_event.program_induction import OPERATORS

    probes = (
        (),
        (1,),
        (2, 1),
        (1, 2, 1),
        (0, -1, 2, 2),
        (3, -2, 0, 3, 1),
        (-4, 5, 2, -4, 0, 1),
    )
    signatures = {
        name: tuple(operator(values) for values in probes)
        for name, operator in OPERATORS.items()
    }

    assert len(OPERATORS) == 9
    assert len(set(signatures.values())) == len(OPERATORS)


def test_g3_composition_executor_matches_sequential_primitive_application():
    from research.nra_event.program_induction import OPERATORS, execute

    values = (3, -2, 3, 0, 5)
    program = ("unique", "sort", "add_two", "reverse")
    expected = values
    for name in program:
        expected = OPERATORS[name](expected)

    assert execute(program, values) == expected


def test_g6_benchmark_strict_mode_reports_zero_sequence_overlap():
    from research.nra_event.benchmark_stateful_sample_efficiency import run

    result = run(
        tasks=1,
        budgets=(4,),
        train_length=8,
        test_sequences=10,
        test_length=8,
        seed=20261223,
        disjoint_sequences=True,
    )

    assert result["configuration"]["sequence_split_protocol"] == "strict_unique_disjoint"
    assert result["configuration"]["train_test_sequence_overlap_reporting"] == "zero by construction"
    assert all(row["mean_train_test_sequence_overlap_per_task"] == 0 for row in result["summary"])
    assert all(row["tasks_with_train_test_sequence_overlap"] == 0 for row in result["summary"])


def test_g6_strict_mode_rejects_unequal_horizons():
    from research.nra_event.benchmark_stateful_sample_efficiency import run

    with pytest.raises(ValueError, match="equal train/test horizons"):
        run(
            tasks=1,
            budgets=(4,),
            train_length=8,
            test_sequences=10,
            test_length=12,
            seed=20261223,
            disjoint_sequences=True,
        )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"train_count": True, "test_count": 1, "sequence_length": 2, "alphabet_size": 2},
        {"train_count": 1, "test_count": False, "sequence_length": 2, "alphabet_size": 2},
        {"train_count": 1, "test_count": 1, "sequence_length": 2.0, "alphabet_size": 2},
        {"train_count": 1, "test_count": 1, "sequence_length": 2, "alphabet_size": True},
    ],
)
def test_strict_g6_split_rejects_non_integer_or_boolean_parameters(kwargs):
    with pytest.raises(TypeError, match="must be integers"):
        sample_disjoint_sequences(random.Random(7), **kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"train_count": 0, "test_count": 1, "sequence_length": 2, "alphabet_size": 2},
        {"train_count": 1, "test_count": -1, "sequence_length": 2, "alphabet_size": 2},
    ],
)
def test_strict_g6_split_rejects_non_positive_parameters(kwargs):
    with pytest.raises(ValueError, match="must be positive"):
        sample_disjoint_sequences(random.Random(7), **kwargs)


def test_strict_g6_split_rejects_non_random_generator():
    with pytest.raises(TypeError, match="rng must be"):
        sample_disjoint_sequences(
            None, train_count=1, test_count=1, sequence_length=2, alphabet_size=2
        )
