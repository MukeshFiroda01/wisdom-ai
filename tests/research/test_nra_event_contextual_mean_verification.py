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
