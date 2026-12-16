from fractions import Fraction

from research.nra_event.behavioral_primitives import discover_affine_primitive


def test_discovers_hidden_affine_rule_from_demonstrations():
    # The learner is not told the operator name or its parameters.
    primitive = discover_affine_primitive([
        ([0, 1, 2], [1, 4, 7]),
        ([3, 5], [10, 16]),
    ])
    assert primitive is not None
    assert primitive.slope == 3
    assert primitive.intercept == 1
    assert primitive.apply([-2, 4, 9]) == (-5, 13, 28)


def test_discovers_fractional_affine_map_exactly():
    primitive = discover_affine_primitive([
        ([0, 2], [1, 2]),
        ([4, 6], [3, 4]),
    ])
    assert primitive is not None
    assert primitive.slope == Fraction(1, 2)
    assert primitive.intercept == 1
    assert primitive.apply([1, 3]) == (
        Fraction(3, 2), Fraction(5, 2)
    )


def test_rejects_underdetermined_nonlinear_and_length_mismatch():
    assert discover_affine_primitive([([2, 2], [5, 5])]) is None
    assert discover_affine_primitive([
        ([0, 1, 2, 3], [0, 1, 4, 9])
    ]) is None
    assert discover_affine_primitive([([1, 2], [2])]) is None
    assert discover_affine_primitive([]) is None


def test_rejects_conflicting_outputs_for_same_input():
    assert discover_affine_primitive([
        ([1, 2], [3, 5]),
        ([1, 3], [4, 7]),
    ]) is None


def test_discovers_two_regimes_and_generalizes_outside_training_range():
    from research.nra_event.behavioral_primitives import (
        discover_piecewise_affine_primitive,
    )

    # Hidden rule: 2*x+1 for x <= -1; -x+4 for x > -1.
    xs = [-3, -2, -1, 0, 1, 2]
    ys = [2 * x + 1 if x <= -1 else -x + 4 for x in xs]
    primitive = discover_piecewise_affine_primitive([(xs, ys)])
    assert primitive is not None
    assert primitive.left.slope == 2
    assert primitive.left.intercept == 1
    assert primitive.right.slope == -1
    assert primitive.right.intercept == 4
    assert primitive.apply([-5, -1, 0, 7]) == (-9, -1, 4, -3)


def test_piecewise_discovery_rejects_simple_affine_and_underdetermined_data():
    from research.nra_event.behavioral_primitives import (
        discover_piecewise_affine_primitive,
    )

    assert discover_piecewise_affine_primitive([
        ([-3, -2, -1, 0, 1, 2], [5, 7, 9, 11, 13, 15])
    ]) is None
    assert discover_piecewise_affine_primitive([
        ([0, 1, 2, 3, 4], [0, 1, 4, 9, 16])
    ]) is None
    import pytest
    with pytest.raises(ValueError):
        discover_piecewise_affine_primitive([([0, 1], [0, 1])], min_points_per_region=1)
