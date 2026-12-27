"""Tests for the uncalibrated G1 boundary-jump diagnostic."""
from __future__ import annotations

import numpy as np

from research.nra_event.contextual_discontinuity_diagnostic import (
    diagnose_boundary_jump,
)


def test_boundary_diagnostic_separates_smooth_curve_from_hard_level_jump():
    rng = np.random.default_rng(20261223)
    x = rng.normal(size=(6000, 2))
    smooth_y = 0.35 * np.tanh(1.5 * x[:, 0]) + rng.normal(scale=0.02, size=len(x))
    step_y = np.where(x[:, 0] < 0.0, 0.35, -0.35) + rng.normal(
        scale=0.02, size=len(x)
    )

    smooth = diagnose_boundary_jump(
        x, smooth_y, gate_feature=0, threshold=0.0, bandwidth=0.35
    )
    step = diagnose_boundary_jump(
        x, step_y, gate_feature=0, threshold=0.0, bandwidth=0.35
    )

    assert smooth["available"]
    assert step["available"]
    assert abs(smooth["jump_left_minus_right"]) < 0.03
    assert abs(step["jump_left_minus_right"]) > 0.65
    assert not smooth["calibrated"]
    assert not step["calibrated"]


def test_boundary_diagnostic_abstains_when_local_windows_are_too_small():
    x = np.zeros((30, 2))
    y = np.zeros(30)
    result = diagnose_boundary_jump(
        x, y, gate_feature=0, threshold=0.0, bandwidth=0.01,
        minimum_region_samples=10,
    )

    assert not result["available"]
    assert result["reason"] == "insufficient_local_samples"


import pytest


@pytest.mark.parametrize("kwargs", [
    {"bandwidth": "0.2"},
    {"threshold": "0.0"},
    {"threshold": True},
    {"bandwidth": float("nan")},
    {"alpha": float("inf")},
    {"alpha": True},
    {"gate_feature": 0.0},
    {"gate_feature": True},
    {"minimum_region_samples": 4.5},
    {"minimum_region_samples": True},
])
def test_boundary_diagnostic_rejects_malformed_scalar_parameters(kwargs):
    x = np.random.default_rng(8).normal(size=(500, 2))
    y = x[:, 0].copy()
    parameters = {
        "gate_feature": 0,
        "threshold": 0.0,
        "bandwidth": 0.35,
        "alpha": 0.05,
        "minimum_region_samples": 40,
    }
    parameters.update(kwargs)
    with pytest.raises(ValueError):
        diagnose_boundary_jump(x, y, **parameters)
