import itertools
import math
import sys

import pytest

from research.nra_event.sampled_polynomial_discovery import (
    _comb,
    _sample_unique_subsets,
    discover_sampled_polynomial_primitive,
)


def test_sampled_discovery_recovers_when_budget_covers_all_subsets():
    coefficients = (2, -1, 1, 1)
    xs = (-3, -2, -1, 0, 1, 2, 3)
    rows = [
        (x, sum(c * x**power for power, c in enumerate(coefficients)))
        for x in xs
    ]
    rows[1] = (rows[1][0], rows[1][1] + 7)
    rows[5] = (rows[5][0], rows[5][1] - 5)

    result = discover_sampled_polynomial_primitive(
        tuple(rows), max_degree=3, tolerance=1, min_inliers=5,
        candidate_budget=100, seed=19,
    )

    assert result.coefficients == coefficients
    assert result.inlier_count == 5


def test_sampled_subset_draws_are_unique_near_full_budget():
    expected = set(itertools.combinations(range(8), 4))
    sampled = list(_sample_unique_subsets(8, 4, len(expected) - 1, seed=7))

    assert len(sampled) == len(expected) - 1
    assert len(set(sampled)) == len(sampled)
    assert set(sampled) <= expected
    assert list(_sample_unique_subsets(8, 4, len(expected) - 1, seed=7)) == sampled


def test_sampled_subset_draws_work_when_combination_count_exceeds_sys_maxsize():
    assert _comb(200, 100) > sys.maxsize
    sampled = list(_sample_unique_subsets(200, 100, 64, seed=23))

    assert len(sampled) == 64
    assert len(set(sampled)) == 64
    assert all(len(item) == 100 and len(set(item)) == 100 for item in sampled)


def test_sampled_discovery_is_deterministic_for_fixed_seed():
    rows = ((-3, 8), (-2, -5), (-1, 7), (0, 2), (1, 19), (2, -8), (3, 4))
    kwargs = dict(max_degree=2, tolerance=0, min_inliers=5, candidate_budget=12, seed=41)
    with pytest.raises(ValueError):
        discover_sampled_polynomial_primitive(rows, **kwargs)
    with pytest.raises(ValueError):
        discover_sampled_polynomial_primitive(rows, **kwargs)


def test_sampled_discovery_rejects_invalid_budget():
    with pytest.raises(ValueError):
        discover_sampled_polynomial_primitive(((0, 1),), candidate_budget=0)
