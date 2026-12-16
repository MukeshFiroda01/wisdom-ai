from __future__ import annotations

import pytest

from research.nra_event.hidden_mode_reuse import HiddenModeLibrary, fit_affine


def _episode(learner: HiddenModeLibrary, slope: float, intercept: float):
    outcomes = []
    for x in (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0):
        outcomes.append(learner.observe((x,), slope * x + intercept))
    return outcomes


def test_learns_two_hidden_modes_and_reuses_first_on_recurrence():
    learner = HiddenModeLibrary(1, residual_tolerance=1e-8)

    first = _episode(learner, 2.0, 1.0)
    assert any(item[2] == "new_mode" for item in first)
    assert len(learner.modes) == 1

    second = _episode(learner, -3.0, 5.0)
    assert any(item[2] == "new_mode" for item in second)
    assert len(learner.modes) == 2

    returned = _episode(learner, 2.0, 1.0)
    assert all(item[2] in {"matched", "reused"} for item in returned)
    assert returned[0][2] == "reused"
    assert len(learner.modes) == 2
    assert learner.reuse_count == 1


def test_predictions_are_prequential_not_selected_using_current_target():
    learner = HiddenModeLibrary(1, residual_tolerance=1e-8)
    _episode(learner, 2.0, 1.0)
    # Current mode predicts 7. The target belongs to another regime (2),
    # but the returned prediction must remain the pre-observation prediction.
    prediction, selected, outcome = learner.observe((3.0,), 2.0)
    assert prediction == pytest.approx(7.0)
    assert selected is None
    assert outcome == "quarantined"


def test_single_outlier_does_not_create_a_mode_and_quarantine_is_cleared():
    learner = HiddenModeLibrary(1, residual_tolerance=1e-8)
    _episode(learner, 2.0, 1.0)
    learner.observe((4.0,), 999.0)
    assert len(learner.modes) == 1
    learner.observe((5.0,), 11.0)
    assert len(learner.modes) == 1
    assert learner.quarantine == []


def test_affine_fit_rejects_rank_deficient_examples():
    assert fit_affine([((1.0,), 2.0), ((1.0,), 3.0)]) is None


def test_rejects_dimension_mismatch_and_non_finite_values():
    learner = HiddenModeLibrary(2)
    with pytest.raises(ValueError):
        learner.observe((1.0,), 2.0)
    with pytest.raises(ValueError):
        learner.observe((1.0, float("nan")), 2.0)
