import numpy as np

from research.nra_event.contextual_mean_verification import (
    verify_contextual_mean_change,
)


class _Zero:
    def apply(self, row):
        return (0.0,)


class _Candidate:
    context_feature = 0
    threshold = 0.0


def test_verifier_detects_held_out_mean_switch():
    rng = np.random.default_rng(2026)
    x = rng.normal(size=(2000, 1))
    lower = x[:, 0] <= 0
    y = np.where(lower, 1.0, -1.0) + rng.standard_t(df=3, size=len(x)) * 0.2
    result = verify_contextual_mean_change(_Zero(), _Candidate(), x, y)
    assert result["accepted"]
    assert result["p_value"] < 0.05
    assert result["mean_residual_difference"] > 1.5


def test_verifier_does_not_confuse_variance_change_with_mean_change():
    rng = np.random.default_rng(2026)
    x = rng.normal(size=(2000, 1))
    lower = x[:, 0] <= 0
    y = rng.normal(size=len(x)) * np.where(lower, 0.1, 1.0)
    result = verify_contextual_mean_change(_Zero(), _Candidate(), x, y)
    assert not result["accepted"]
    assert result["p_value"] > 0.05
    assert result["residual_variance_ratio"] > 10.0


def test_verifier_abstains_when_a_region_is_too_small():
    x = np.linspace(-1.0, 1.0, 30).reshape(-1, 1)
    y = np.zeros(30)
    result = verify_contextual_mean_change(
        _Zero(), _Candidate(), x, y, minimum_region_samples=20
    )
    assert not result["accepted"]
    assert result["reason"] == "insufficient_region_samples"


def test_verifier_rejects_malformed_validation_data():
    result = verify_contextual_mean_change(
        _Zero(), _Candidate(), [[0.0], [1.0]], [0.0]
    )
    assert not result["accepted"]
    assert result["reason"] == "shape_mismatch"


def test_welch_t_probability_matches_reference_value():
    from research.nra_event.contextual_mean_verification import _student_t_two_sided_p

    assert abs(_student_t_two_sided_p(2.0, 10.0) - 0.073388) < 1e-5
    assert _student_t_two_sided_p(0.0, 10.0) == 1.0


def test_heteroscedastic_heavy_tail_null_has_controlled_false_acceptance():
    rng = np.random.default_rng(20261219)
    accepted = 0
    repetitions = 800
    for _ in range(repetitions):
        x = rng.normal(size=(200, 1))
        lower = x[:, 0] <= 0.0
        scales = np.where(lower, 0.1, 1.0)
        y = rng.standard_t(df=4, size=len(x)) * scales
        result = verify_contextual_mean_change(_Zero(), _Candidate(), x, y)
        accepted += int(result["accepted"])
    # A deliberately loose Monte Carlo guard: this is a regression test,
    # not a claim that this one finite simulation proves universal calibration.
    assert accepted / repetitions < 0.09



def test_student_t_probability_rejects_nan_statistic():
    from research.nra_event.contextual_mean_verification import _student_t_two_sided_p

    import pytest

    with pytest.raises(ValueError, match="must not be NaN"):
        _student_t_two_sided_p(float("nan"), 10.0)


def test_verifier_reports_extreme_finite_inputs_as_unavailable_not_significant():
    x = np.linspace(-1.0, 1.0, 200).reshape(-1, 1)
    y = 1.0e200 * (np.where(x[:, 0] <= 0.0, 1.0, -1.0) + 0.5 * x[:, 0])
    result = verify_contextual_mean_change(_Zero(), _Candidate(), x, y)
    assert not result["accepted"]
    assert result["p_value"] is None
    assert result["reason"] == "numerical_overflow"


def test_welch_degrees_of_freedom_avoids_finite_intermediate_overflow():
    # Each variance component is finite and the Welch denominator is finite,
    # but squaring their unscaled sum overflows IEEE-754 float64.
    x = np.concatenate((np.full(20, -1.0), np.full(20, 1.0))).reshape(-1, 1)
    y = np.tile(np.array([-0.5e78, 0.5e78]), 20)
    result = verify_contextual_mean_change(_Zero(), _Candidate(), x, y)
    assert result["p_value"] == 1.0
    assert np.isfinite(result["degrees_of_freedom"])
    assert result["degrees_of_freedom"] > 0.0

def test_verifier_abstains_when_both_residual_regions_have_zero_variance():
    x = np.concatenate((np.full(40, -1.0), np.full(40, 1.0))).reshape(-1, 1)
    y = np.concatenate((np.ones(40), -np.ones(40)))
    result = verify_contextual_mean_change(_Zero(), _Candidate(), x, y)
    assert not result["accepted"]
    assert result["p_value"] is None
    assert result["reason"] == "zero_residual_variance"


def test_verifier_abstains_on_zero_variance_even_when_region_means_match():
    x = np.concatenate((np.full(40, -1.0), np.full(40, 1.0))).reshape(-1, 1)
    y = np.zeros(80)
    result = verify_contextual_mean_change(_Zero(), _Candidate(), x, y)
    assert not result["accepted"]
    assert result["p_value"] is None
    assert result["reason"] == "zero_residual_variance"



def test_verifier_abstains_on_infinite_context_feature():
    class _InfiniteFeature:
        context_feature = float("inf")
        threshold = 0.0

    x = np.linspace(-1.0, 1.0, 80).reshape(-1, 1)
    y = np.ones(80)
    result = verify_contextual_mean_change(_Zero(), _InfiniteFeature(), x, y)
    assert not result["accepted"]
    assert result["p_value"] is None
    assert result["reason"] == "invalid_input"


def test_verifier_output_is_strict_json_when_one_region_variance_is_zero():
    import json

    rng = np.random.default_rng(20261221)
    x = np.concatenate((np.full(40, -1.0), np.full(40, 1.0))).reshape(-1, 1)
    y = np.concatenate((np.ones(40), rng.normal(size=40)))
    result = verify_contextual_mean_change(_Zero(), _Candidate(), x, y)
    assert result["lower_residual_variance"] == 0.0
    assert result["upper_residual_variance"] > 0.0
    assert result["residual_variance_ratio"] is None
    json.dumps(result, allow_nan=False)


def test_verifier_output_is_strict_json_when_variance_ratio_overflows():
    import json

    x = np.concatenate((np.full(40, -1.0), np.full(40, 1.0))).reshape(-1, 1)
    lower = np.tile(np.array([-1.0e-100, 1.0e-100]), 20)
    upper = np.tile(np.array([-1.0e100, 1.0e100]), 20)
    y = np.concatenate((lower, upper))
    result = verify_contextual_mean_change(_Zero(), _Candidate(), x, y)
    assert result["lower_residual_variance"] > 0.0
    assert result["upper_residual_variance"] > 0.0
    assert result["residual_variance_ratio"] is None
    json.dumps(result, allow_nan=False)


def test_student_t_probability_matches_scipy_over_seeded_reference_grid():
    import pytest
    student_t = pytest.importorskip("scipy.stats").t
    from research.nra_event.contextual_mean_verification import _student_t_two_sided_p

    statistics = (0.0, 0.1, 1.0, 2.0, 5.0, 12.0, 40.0)
    degrees = (1.0, 2.0, 3.0, 5.0, 10.0, 30.0, 100.0, 1000.0)
    for df in degrees:
        for statistic in statistics:
            expected = float(2.0 * student_t.sf(abs(statistic), df))
            actual = _student_t_two_sided_p(statistic, df)
            assert abs(actual - expected) <= max(2e-10, expected * 2e-8)


def test_verifier_rejects_non_integer_region_minimum():
    import pytest

    x = np.linspace(-1.0, 1.0, 100).reshape(-1, 1)
    y = np.where(x[:, 0] <= 0.0, 1.0, -1.0)
    with pytest.raises(ValueError, match="minimum_region_samples"):
        verify_contextual_mean_change(
            _Zero(), _Candidate(), x, y, minimum_region_samples=2.5
        )


def test_verifier_rejects_boolean_or_non_numeric_alpha_and_boolean_feature():
    import pytest

    x = np.linspace(-1.0, 1.0, 80).reshape(-1, 1)
    y = np.where(x[:, 0] <= 0.0, 1.0, -1.0)
    for alpha in (True, float("nan"), "0.05"):
        with pytest.raises(ValueError):
            verify_contextual_mean_change(_Zero(), _Candidate(), x, y, alpha=alpha)

    class _BooleanFeature:
        context_feature = True
        threshold = 0.0

    result = verify_contextual_mean_change(_Zero(), _BooleanFeature(), x, y)
    assert not result["accepted"]
    assert result["p_value"] is None
    assert result["reason"] == "invalid_input"
