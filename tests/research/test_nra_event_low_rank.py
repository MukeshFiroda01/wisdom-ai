import numpy as np

from research.nra_event.benchmark_low_rank import (
    factorize,
    low_rank_matvec,
    make_matrix,
    run_case,
    randomized_factorize,
    run_randomized_case,
)


def test_low_rank_factorization_reconstructs_full_rank_matrix_with_small_error():
    matrix = make_matrix(32, "flat", 7)
    factors = factorize(matrix, 32)
    vector = np.random.default_rng(8).standard_normal(32).astype(np.float32)
    actual = low_rank_matvec(factors, vector)
    expected = matrix @ vector
    assert np.allclose(actual, expected, rtol=2e-4, atol=2e-4)


def test_decaying_spectrum_is_approximated_better_at_higher_rank():
    matrix = make_matrix(64, "decay", 9)
    vector = np.random.default_rng(10).standard_normal(64).astype(np.float32)
    low = low_rank_matvec(factorize(matrix, 4), vector)
    high = low_rank_matvec(factorize(matrix, 16), vector)
    expected = matrix @ vector
    assert np.linalg.norm(expected - high) < np.linalg.norm(expected - low)


def test_flat_spectrum_does_not_hide_large_truncation_error():
    matrix = make_matrix(64, "flat", 11)
    vector = np.random.default_rng(12).standard_normal(64).astype(np.float32)
    approx = low_rank_matvec(factorize(matrix, 4), vector)
    expected = matrix @ vector
    relative_error = np.linalg.norm(expected - approx) / np.linalg.norm(expected)
    assert relative_error > 0.5


def test_benchmark_reports_build_cost_quality_and_payload():
    result = run_case(32, 8, "decay", 4, 2)
    assert result["factorization_build_ms"] >= 0
    assert result["max_relative_l2_error"] >= 0
    assert result["factor_payload_bytes"] < result["dense_payload_bytes"]
    assert result["low_rank_build_plus_query_ms"] >= result["low_rank_query_batch_ms"]



def test_randomized_factorization_tracks_exact_leading_subspace_on_decay_matrix():
    matrix = make_matrix(64, "decay", 21)
    vector = np.random.default_rng(22).standard_normal(64).astype(np.float32)
    exact = low_rank_matvec(factorize(matrix, 8), vector)
    randomized = low_rank_matvec(
        randomized_factorize(matrix, 8, oversampling=12, power_iterations=3, seed=23),
        vector,
    )
    expected = matrix @ vector
    exact_error = np.linalg.norm(expected - exact)
    randomized_error = np.linalg.norm(expected - randomized)
    assert randomized_error <= exact_error * 1.25 + 1e-5


def test_randomized_factorization_rejects_invalid_rank_and_options():
    matrix = make_matrix(16, "decay", 24)
    import pytest

    with pytest.raises(ValueError):
        randomized_factorize(matrix, 16)
    with pytest.raises(ValueError):
        randomized_factorize(matrix, 4, oversampling=-1)


def test_randomized_benchmark_reports_method_and_build_amortization():
    result = run_randomized_case(32, 8, "decay", 4, 2, oversampling=4, power_iterations=1)
    assert result["method"] == "randomized_svd"
    assert result["factorization_build_ms"] >= 0
    assert result["low_rank_build_plus_query_ms"] >= result["low_rank_query_batch_ms"]
