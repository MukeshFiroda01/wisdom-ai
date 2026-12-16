from fractions import Fraction

from research.nra_event.hybrid_primitives import discover_hybrid_affine_primitive


def _target(x):
    if x[0] <= 0:
        return 2 * x[0] + 3 * x[1] - x[2] + 4
    return -x[0] + 2 * x[1] + 4 * x[2] - 3


def test_discovers_multivariable_piecewise_affine_rule():
    examples = [
        ((x, y, z), _target((x, y, z)))
        for x in range(-3, 4)
        for y in range(-2, 3)
        for z in (-2, 0, 2)
    ]
    model = discover_hybrid_affine_primitive(examples)
    assert model is not None
    assert model.threshold_feature == 0
    # Thresholds in (0, 1) implement x <= 0 for integer observations.
    assert model.threshold == Fraction(1, 2)
    for x in range(-6, 7):
        for y, z in ((-3, 1), (2, -2), (4, 3)):
            assert model.apply((x, y, z)) == _target((x, y, z))


def test_rejects_global_affine_and_dimension_mismatch():
    linear = [((x, y), 3 * x - 2 * y + 5) for x in range(-3, 4) for y in range(-2, 3)]
    assert discover_hybrid_affine_primitive(linear) is None
    assert discover_hybrid_affine_primitive([((1, 2), 3), ((1,), 4)]) is None


def test_rejects_conflicting_duplicate_inputs():
    assert discover_hybrid_affine_primitive([((0, 1), 2), ((0, 1), 3)]) is None
