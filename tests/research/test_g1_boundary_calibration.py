"""Fast smoke tests for the G1 null-calibration harness."""
from __future__ import annotations

import pytest

from research.nra_calibration.g1_boundary_calibration import run_calibration


def test_calibration_counts_abstentions_and_keeps_null_families_separate():
    result = run_calibration(
        tasks_per_family=2,
        train_size=120,
        validation_size=400,
        seed=17,
        families=("smooth_nonlinear", "heteroskedastic_context"),
        bandwidths=(0.35,),
    )
    assert result["tasks_per_family"] == 2
    assert len(result["families"]) == 2
    for family in result["families"]:
        row = family["per_bandwidth"]["0.35"]
        assert row["false_accepts"] <= 2
        assert family["any_bandwidth_false_accepts"] <= 2
        assert family["any_bandwidth_false_acceptance_rate_all_tasks"] <= 1.0
        assert row["all_null_tasks"] == 2
        assert row["diagnostic_available_tasks"] <= 2
        assert row["abstentions_or_no_candidate"] == 2 - row["diagnostic_available_tasks"]


def test_calibration_rejects_unregistered_null_family():
    with pytest.raises(ValueError, match="predeclared"):
        run_calibration(
            tasks_per_family=1, train_size=120, validation_size=400,
            families=("made_up_null",),
        )



def test_calibration_reports_joint_false_acceptance_across_bandwidths():
    result = run_calibration(
        tasks_per_family=3,
        train_size=120,
        validation_size=400,
        seed=29,
        families=("smooth_nonlinear",),
        bandwidths=(0.25, 0.35, 0.50),
    )
    family = result["families"][0]
    per_bandwidth = family["per_bandwidth"]
    individual = [row["false_accepts"] for row in per_bandwidth.values()]
    joint = family["any_bandwidth_false_accepts"]
    assert max(individual, default=0) <= joint <= sum(individual)
    assert 0 <= family["any_bandwidth_false_acceptance_rate_all_tasks"] <= 1
    assert len(family["any_bandwidth_false_acceptance_wilson_95"]) == 2


@pytest.mark.parametrize("bandwidth", [float("nan"), float("inf"), float("-inf")])
def test_calibration_rejects_non_finite_bandwidths(bandwidth):
    with pytest.raises(ValueError, match="finite, positive"):
        run_calibration(
            tasks_per_family=1,
            train_size=120,
            validation_size=400,
            families=("smooth_nonlinear",),
            bandwidths=(bandwidth,),
        )


def test_calibration_reports_predeclared_one_percent_familywise_sensitivity():
    result = run_calibration(
        tasks_per_family=4,
        train_size=120,
        validation_size=400,
        seed=31,
        families=("smooth_gradual_transition",),
        bandwidths=(0.25, 0.35, 0.50),
    )
    family = result["families"][0]
    assert result["target_familywise_alpha"] == 0.01
    assert result["bonferroni_per_bandwidth_alpha"] == pytest.approx(0.01 / 3)
    assert family["any_bandwidth_corrected_false_accepts"] <= family["any_bandwidth_false_accepts"]
    for row in family["per_bandwidth"].values():
        assert row["corrected_false_accepts"] <= row["false_accepts"]
