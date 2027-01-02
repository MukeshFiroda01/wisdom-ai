from __future__ import annotations

import pytest

from research.nra_event.shack_synth_demo_spike import (
    HELDOUT,
    TRAIN,
    UPSTREAM_COMMIT,
    _validate_disjoint_split,
)


def test_predeclared_finite_demonstrations_have_unique_disjoint_inputs():
    _validate_disjoint_split(TRAIN, HELDOUT)
    assert UPSTREAM_COMMIT == "556b529433d0f4b73c9cd5c05671528fa48458ed"
    assert len(TRAIN) == 8
    assert len(HELDOUT) == 7


@pytest.mark.parametrize(
    ("train", "heldout", "message"),
    [
        (((1, 2), (1, 3)), ((4, 5),), "training demonstration inputs must be unique"),
        (((1, 2),), ((4, 5), (4, 6)), "held-out demonstration inputs must be unique"),
        (((1, 2),), ((1, 3),), "training and held-out inputs overlap"),
    ],
)
def test_demo_split_validator_rejects_duplicate_or_overlapping_inputs(train, heldout, message):
    with pytest.raises(ValueError, match=message):
        _validate_disjoint_split(train, heldout)
