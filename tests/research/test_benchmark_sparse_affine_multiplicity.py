import numpy as np

from research.nra_event.benchmark_sparse_affine_multiplicity import (
    _candidate_bics,
    _identifiability_diagnostic,
    _seed_cluster_bootstrap_ratio,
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



def test_seed_cluster_bootstrap_is_deterministic_and_bounded():
    numerators = [1, 0, 2, 0, 1, 0]
    denominators = [10, 8, 9, 7, 10, 6]

    first = _seed_cluster_bootstrap_ratio(numerators, denominators, seed=19)
    second = _seed_cluster_bootstrap_ratio(numerators, denominators, seed=19)

    assert first == second
    assert first is not None
    assert 0.0 <= first[0] <= first[1] <= 1.0


def test_seed_cluster_bootstrap_marks_zero_fdr_as_boundary():
    assert _seed_cluster_bootstrap_ratio([0, 0, 0], [10, 8, 9]) is None


def test_seed_cluster_bootstrap_rejects_invalid_cluster_counts():
    import pytest

    with pytest.raises(ValueError):
        _seed_cluster_bootstrap_ratio([1, 0], [2])
    with pytest.raises(ValueError):
        _seed_cluster_bootstrap_ratio([True, 0], [2, 2])
    with pytest.raises(ValueError):
        _seed_cluster_bootstrap_ratio([3, 0], [2, 2])
    with pytest.raises(ValueError):
        _seed_cluster_bootstrap_ratio([1, 0], [2, 2], resamples=99)



def test_identifiability_diagnostic_is_descriptive_and_seed_clustered():
    records = [
        (11, [(0.0, (0, 1)), (5.0, (0,))], (0, 1), [0.01, 0.9, 0.02]),
        (11, [(0.0, (0, 2)), (5.0, (0, 1))], (0, 1), [0.01, 0.9, 0.02]),
        (12, [(0.0, (0, 1)), (5.0, (0,))], (0, 1), [0.02, 0.8, 0.01]),
        (12, [(0.0, (0, 2)), (5.0, (0, 1))], (0, 1), [0.01, 0.02, 0.9]),
    ]

    result = _identifiability_diagnostic(records, threshold=2.0, seed=7)

    assert result["correct"]["tasks"] == 2
    assert result["wrong_accepted"]["tasks"] == 2
    assert result["correct"]["mean_selected_minus_true_residual_fraction"] == 0.0
    assert result["wrong_accepted"]["mean_selected_minus_true_residual_fraction"] == 0.0
    assert result["wrong_accepted"]["seed_weighted_mean_selected_minus_true_residual_fraction"] == 0.0
    assert result["wrong_accepted"]["seed_clusters_with_observations"] == 2
    assert result["wrong_accepted"]["seed_cluster_bootstrap_95_for_seed_weighted_mean_difference"] is not None
    negative = _identifiability_diagnostic([records[1]], threshold=2.0, seed=7)
    positive = _identifiability_diagnostic([records[3]], threshold=2.0, seed=7)
    assert negative["wrong_accepted"]["mean_selected_minus_true_residual_fraction"] < 0.0
    assert positive["wrong_accepted"]["mean_selected_minus_true_residual_fraction"] > 0.0
    assert "not a calibrated classifier" in result["interpretation"]
