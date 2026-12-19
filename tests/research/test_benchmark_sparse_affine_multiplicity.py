import numpy as np

from research.nra_event.benchmark_sparse_affine_multiplicity import (
    _candidate_bics,
    _make_task,
    _score_tasks,
    _wilson,
)


def test_candidate_enumeration_contains_all_37_models_for_eight_features():
    rng = np.random.default_rng(4)
    x = rng.normal(size=(40, 8))
    y = 0.5 + 1.2 * x[:, 0] - 0.7 * x[:, 1]

    candidates = _candidate_bics(x, y)

    assert len(candidates) == 1 + 8 + 28
    assert candidates[0][1] == (0, 1)


def test_task_generation_is_reproducible_for_fixed_seed():
    first = _make_task(
        np.random.default_rng(91),
        n=180,
        support=(0, 1),
        distractors=3,
        independent_fraction=0.02,
        correlation=0.9999,
        noise=0.2,
    )
    second = _make_task(
        np.random.default_rng(91),
        n=180,
        support=(0, 1),
        distractors=3,
        independent_fraction=0.02,
        correlation=0.9999,
        noise=0.2,
    )

    np.testing.assert_array_equal(first[0], second[0])
    np.testing.assert_array_equal(first[1], second[1])


def test_scoring_keeps_wrong_acceptances_and_abstentions_separate():
    records = [
        ([(0.0, (0, 1)), (5.0, (0,))], (0, 1)),
        ([(0.0, (0, 2)), (1.0, (0, 1))], (0, 1)),
        ([(0.0, (0, 2)), (3.0, (0, 1))], (0, 1)),
    ]

    result = _score_tasks(records, threshold=2.0)

    assert result["tasks"] == 3
    assert result["correct"] == 1
    assert result["wrong_accepted"] == 1
    assert result["abstained"] == 1
    assert result["coverage"] == 2 / 3
    assert result["false_discovery_fraction_among_acceptances"] == 0.5


def test_larger_ambiguity_margin_never_increases_coverage():
    records = [
        ([(0.0, (0, 1)), (3.0, (0,))], (0, 1)),
        ([(0.0, (0, 2)), (8.0, (0, 1))], (0, 1)),
        ([(0.0, (0, 1)), (20.0, (1,))], (0, 1)),
    ]

    low = _score_tasks(records, threshold=2.0)
    high = _score_tasks(records, threshold=7.0)

    assert high["coverage"] <= low["coverage"]
    assert high["abstained"] >= low["abstained"]


def test_wilson_interval_is_bounded_and_contains_observed_rate():
    interval = _wilson(3, 10)

    assert interval is not None
    assert 0.0 <= interval[0] <= 0.3 <= interval[1] <= 1.0
