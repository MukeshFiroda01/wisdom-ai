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
