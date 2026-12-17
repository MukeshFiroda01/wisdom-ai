from research.nra_event.behavioral_primitive_discovery import (
    AffinePrimitive,
    compose_affine_primitives,
    discover_affine_primitive,
    verify_primitive,
)


def test_discovers_integer_affine_primitive_from_observations():
    primitive = discover_affine_primitive(((0, 7), (2, 13), (-3, -2)))
    assert primitive == AffinePrimitive(3, 7)
    assert primitive.apply((1, 4, -2)) == (10, 19, 1)


def test_rejects_underdetermined_and_inconsistent_observations():
    import pytest

    with pytest.raises(ValueError, match="at least two"):
        discover_affine_primitive(((1, 3),))
    with pytest.raises(ValueError, match="distinct"):
        discover_affine_primitive(((1, 3), (1, 3)))
    with pytest.raises(ValueError, match="no bounded"):
        discover_affine_primitive(((0, 0), (1, 1), (2, 5)), coefficient_bound=8)


def test_composition_constructs_new_behaviour_and_verifies_holdout():
    scale = discover_affine_primitive(((0, 0), (2, 6), (5, 15)))
    shift = discover_affine_primitive(((0, 4), (2, 10), (-1, 1)))
    composed = compose_affine_primitives(scale, shift)
    assert composed == AffinePrimitive(9, 4)
    assert verify_primitive(composed, ((-2, -14), (0, 4), (7, 67)))
    assert not verify_primitive(composed, ((3, 32),))


def test_rejects_multiple_valid_rules_when_observations_are_ambiguous():
    import pytest

    with pytest.raises(ValueError, match="unique"):
        discover_affine_primitive(((0, 0), (1, 1)), coefficient_bound=2)
