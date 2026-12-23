"""G1 construct-validity characterization for smooth versus discontinuous controls.

These tests do not repair the Welch verifier. They make its current limitation
executable and prevent the smooth-control false acceptance from being mistaken
for evidence of a hard regime switch.
"""
from __future__ import annotations

import numpy as np

from research.nra_event.contextual_mean_verification import (
    verify_contextual_mean_change,
)


class _ZeroBaseline:
    def apply(self, row):
        return (0.0,)


class _ZeroThresholdCandidate:
    context_feature = 0
    threshold = 0.0


def _smooth_tanh(x: np.ndarray) -> np.ndarray:
    return 0.35 * np.tanh(1.5 * x)


def _hard_switch(x: np.ndarray) -> np.ndarray:
    return np.where(x <= 0.0, 0.35, -0.35)


def test_smooth_control_is_continuous_at_the_proposed_threshold():
    epsilons = np.array([1e-2, 1e-4, 1e-6, 1e-8])
    left = _smooth_tanh(-epsilons)
    right = _smooth_tanh(epsilons)
    jumps = np.abs(left - right)

    assert np.all(np.diff(jumps) < 0.0)
    assert jumps[-1] < 1e-7


def test_hard_switch_control_has_a_nonzero_threshold_jump():
    epsilon = 1e-8
    left = _hard_switch(np.array([-epsilon]))[0]
    right = _hard_switch(np.array([epsilon]))[0]

    assert abs(left - right) == 0.7


def test_current_mean_verifier_accepts_smooth_control_as_if_it_were_a_switch():
    """Characterize the known defect; acceptance is NOT evidence of a jump."""
    rng = np.random.default_rng(20261223)
    x = rng.normal(size=(2000, 1))
    y = _smooth_tanh(x[:, 0]) + rng.normal(scale=0.04, size=len(x))

    result = verify_contextual_mean_change(
        _ZeroBaseline(), _ZeroThresholdCandidate(), x, y
    )

    # This passing assertion records the present false-positive mechanism.
    # A future continuity-aware verifier should replace this characterization
    # with a test that rejects the smooth control.
    assert result["accepted"]
    assert result["p_value"] < 0.05
    assert result["reason"] == "mean_difference_detected"


def test_current_mean_verifier_detects_a_true_step_control():
    rng = np.random.default_rng(20261224)
    x = rng.normal(size=(2000, 1))
    y = _hard_switch(x[:, 0]) + rng.normal(scale=0.04, size=len(x))

    result = verify_contextual_mean_change(
        _ZeroBaseline(), _ZeroThresholdCandidate(), x, y
    )

    assert result["accepted"]
    assert result["p_value"] < 0.05
