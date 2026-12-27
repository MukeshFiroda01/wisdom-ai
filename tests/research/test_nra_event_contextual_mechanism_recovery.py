import numpy as np

from research.nra_event.benchmark_contextual_mechanism_recovery import (
    EXPECTED,
    mechanism_recovery,
)
from research.nra_event.contextual_sparse_affine import ContextualSparseAffineMap
from research.nra_event.noisy_sparse_affine_discovery import NoisySparseAffineMap, NoisySparseOutputRule


def _candidate(context=0, threshold=0.0, lower_support=(1, 3), upper_support=(2, 4),
               lower_coeff=(1.2, 2.0, -0.5), upper_coeff=(-0.7, -1.5, 0.8)):
    lower = NoisySparseAffineMap(12, (NoisySparseOutputRule(lower_support, lower_coeff, 0.01, 1.0),))
    upper = NoisySparseAffineMap(12, (NoisySparseOutputRule(upper_support, upper_coeff, 0.01, 1.0),))
    return ContextualSparseAffineMap(12, context, threshold, lower, upper, 2.0)


def test_exact_mechanism_requires_every_ground_truth_component():
    result = mechanism_recovery(_candidate())
    assert result["exact_mechanism_recovered"]
    assert all(result[key] for key in (
        "context_feature_exact", "threshold_within_absolute_tolerance",
        "lower_support_exact", "upper_support_exact",
        "lower_coefficients_within_tolerance", "upper_coefficients_within_tolerance",
    ))


def test_wrong_context_or_support_is_not_exact_recovery():
    assert not mechanism_recovery(_candidate(context=5))["exact_mechanism_recovered"]
    assert not mechanism_recovery(_candidate(lower_support=(1, 5)))["exact_mechanism_recovered"]


def test_threshold_and_coefficient_tolerances_are_enforced():
    assert not mechanism_recovery(_candidate(threshold=0.10001))["exact_mechanism_recovered"]
    assert not mechanism_recovery(_candidate(upper_coeff=(-0.7, -1.2, 0.8)))["exact_mechanism_recovered"]


def test_abstention_counts_as_non_recovery():
    result = mechanism_recovery(None)
    assert not result["candidate_present"]
    assert not result["exact_mechanism_recovered"]
