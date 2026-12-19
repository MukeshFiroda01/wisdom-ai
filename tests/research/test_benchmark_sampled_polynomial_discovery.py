import pytest

from research.nra_event.benchmark_sampled_polynomial_discovery import (
    _seed_cluster_ratio_bootstrap_interval,
    _seed_cluster_t_interval,
    _wilson_interval,
    run_comparison,
)


def test_wilson_interval_contains_observed_rate_and_is_bounded():
    interval = _wilson_interval(5, 10)

    assert 0.0 <= interval[0] <= 0.5 <= interval[1] <= 1.0


def test_wilson_interval_handles_zero_and_full_successes():
    zero = _wilson_interval(0, 100)
    full = _wilson_interval(100, 100)

    assert zero[0] == 0.0
    assert zero[1] < 0.05
    assert full[0] > 0.95
    assert full[1] == 1.0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"observation_counts": ()},
        {"observation_counts": (7, 7)},
        {"observation_counts": (7, True)},
        {"trials_per_seed": True},
        {"candidate_budget": 0},
    ],
)
def test_benchmark_rejects_invalid_parameters(kwargs):
    with pytest.raises(ValueError):
        run_comparison([1], **kwargs)


def test_benchmark_reports_confidence_intervals_and_timing_order():
    result = run_comparison(
        [1], trials_per_seed=1, observation_counts=(7,),
        degree=3, outlier_count=2, candidate_budget=64,
    )

    assert result["timing_order"].startswith("alternated")
    row = result["results"][0]
    for method in ("exhaustive", "sampled"):
        assert len(row[method]["recovery_rate_wilson_95_ci"]) == 2
        assert len(row[method]["wrong_acceptance_rate_wilson_95_ci"]) == 2


def test_benchmark_accepts_negative_seed_without_false_sampled_abstention():
    result = run_comparison(
        [-1], trials_per_seed=1, observation_counts=(7,),
        degree=3, outlier_count=2, candidate_budget=64,
    )

    assert result["results"][0]["sampled"]["abstentions"] == 0


def test_seed_cluster_interval_uses_seed_level_variation():
    interval = _seed_cluster_t_interval([10, 8, 9, 7], 10)

    assert interval is not None
    assert interval[0] <= 0.85 <= interval[1]
    assert interval[0] > 0.0


def test_seed_cluster_interval_is_unavailable_with_one_seed():
    assert _seed_cluster_t_interval([10], 10) is None


def test_benchmark_does_not_hide_unexpected_value_error_as_abstention(monkeypatch):
    import research.nra_event.benchmark_sampled_polynomial_discovery as benchmark

    def unexpected_failure(*args, **kwargs):
        raise ValueError("unexpected validation defect")

    monkeypatch.setattr(benchmark, "discover_robust_polynomial_primitive", unexpected_failure)
    with pytest.raises(ValueError, match="unexpected validation defect"):
        benchmark.run_comparison(
            [1], trials_per_seed=1, observation_counts=(7,),
            degree=3, outlier_count=2, candidate_budget=64,
        )


@pytest.mark.parametrize(
    "rates,trials",
    [
        ([True, 1], 2),
        ([1.5, 1], 2),
        ([-1, 1], 2),
        ([3, 1], 2),
        ([1, 1], True),
        ([1, 1], 0),
    ],
)
def test_seed_cluster_interval_rejects_invalid_counts(rates, trials):
    with pytest.raises(ValueError):
        _seed_cluster_t_interval(rates, trials)


@pytest.mark.parametrize(
    "successes,total,z",
    [
        (True, 10, 1.96),
        (1.5, 10, 1.96),
        (1, True, 1.96),
        (1, 10, 0),
        (1, 10, -1.96),
        (1, 10, float("nan")),
        (1, 10, float("inf")),
        (1, 10, "1.96"),
        (1, 10, 10**1000),
        (1, 10, 1e200),
    ],
)
def test_wilson_interval_rejects_invalid_inputs(successes, total, z):
    with pytest.raises(ValueError):
        _wilson_interval(successes, total, z)


def test_fdr_cluster_bootstrap_is_deterministic_and_bounded():
    numerators = [1, 0, 2, 0, 1, 0]
    denominators = [10, 8, 9, 7, 10, 6]

    first = _seed_cluster_ratio_bootstrap_interval(numerators, denominators, seed=17)
    second = _seed_cluster_ratio_bootstrap_interval(numerators, denominators, seed=17)

    assert first == second
    assert first is not None
    observed = sum(numerators) / sum(denominators)
    assert 0.0 <= first[0] <= observed <= first[1] <= 1.0


@pytest.mark.parametrize(
    "numerators,denominators",
    [
        ([0], [0]),
        ([0, 0], [10, 10]),
        ([10, 10], [10, 10]),
    ],
)
def test_fdr_cluster_bootstrap_is_unavailable_at_boundary_rates(numerators, denominators):
    assert _seed_cluster_ratio_bootstrap_interval(numerators, denominators) is None


@pytest.mark.parametrize(
    "numerators,denominators",
    [
        ([0, 1], [1]),
        ([True, 1], [2, 2]),
        ([3, 1], [2, 2]),
        ([-1, 0], [2, 2]),
    ],
)
def test_fdr_cluster_bootstrap_rejects_invalid_counts(numerators, denominators):
    with pytest.raises(ValueError):
        _seed_cluster_ratio_bootstrap_interval(numerators, denominators)


def test_fdr_cluster_bootstrap_rejects_invalid_resample_configuration():
    with pytest.raises(ValueError):
        _seed_cluster_ratio_bootstrap_interval([1, 0], [2, 2], resamples=99)
    with pytest.raises(ValueError):
        _seed_cluster_ratio_bootstrap_interval([1, 0], [2, 2], seed=True)
