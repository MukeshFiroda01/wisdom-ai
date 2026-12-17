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


def test_rejects_rule_outside_search_bound():
    import pytest

    with pytest.raises(ValueError, match="no bounded"):
        discover_affine_primitive(((0, 0), (1, 5)), coefficient_bound=2)


def test_rejects_non_integer_and_boolean_observations_without_coercion():
    import pytest

    with pytest.raises(TypeError, match="integers"):
        discover_affine_primitive(((0.5, 1), (1.5, 3)))
    with pytest.raises(TypeError, match="integers"):
        discover_affine_primitive(((False, 0), (1, 2)))


def test_rejects_boolean_and_non_integer_search_bounds():
    import pytest

    with pytest.raises(TypeError, match="coefficient_bound"):
        discover_affine_primitive(((0, 0), (1, 1)), coefficient_bound=True)
    with pytest.raises(TypeError, match="coefficient_bound"):
        discover_affine_primitive(((0, 0), (1, 1)), coefficient_bound=2.5)


def test_rejects_malformed_observation_shapes():
    import pytest

    with pytest.raises(ValueError, match="two-item"):
        discover_affine_primitive(((0, 0, 1), (1, 1)))
    with pytest.raises(ValueError, match="two-item"):
        discover_affine_primitive(((0,), (1, 1)))
    with pytest.raises(TypeError, match="integers"):
        discover_affine_primitive(((0, "zero"), (1, 1)))


def test_verifier_rejects_invalid_observations_and_empty_input():
    import pytest

    primitive = AffinePrimitive(2, 1)
    assert not verify_primitive(primitive, ())
    with pytest.raises(TypeError, match="integers"):
        verify_primitive(primitive, ((True, 3),))
    with pytest.raises(TypeError, match="AffinePrimitive"):
        verify_primitive(object(), ((1, 3),))


def test_affine_primitive_rejects_boolean_coefficients_and_inputs():
    import pytest

    with pytest.raises(TypeError, match="multiplier"):
        AffinePrimitive(True, 0)
    with pytest.raises(TypeError, match="offset"):
        AffinePrimitive(1, False)
    with pytest.raises(TypeError, match="value"):
        AffinePrimitive(1, 0)(True)


def test_exhaustive_small_integer_affine_discovery_and_composition():
    # Deterministic property-style coverage over a complete small coefficient grid.
    observations = ((-3, None), (-1, None), (2, None), (5, None))
    for multiplier in range(-3, 4):
        for offset in range(-3, 4):
            examples = tuple((x, multiplier * x + offset) for x, _ in observations)
            learned = discover_affine_primitive(examples, coefficient_bound=3)
            assert learned == AffinePrimitive(multiplier, offset)
            first = AffinePrimitive(multiplier, offset)
            second = AffinePrimitive(offset, multiplier)
            combined = compose_affine_primitives(first, second)
            for x in range(-5, 6):
                assert combined(x) == second(first(x))


def test_rejects_non_integer_slope_and_conflicting_duplicate_inputs():
    import pytest

    with pytest.raises(ValueError, match="no bounded integer-affine"):
        discover_affine_primitive(((0, 0), (2, 1)))
    with pytest.raises(ValueError, match="no bounded integer-affine"):
        discover_affine_primitive(((0, 0), (1, 1), (1, 2)))


def test_large_coefficient_bound_does_not_require_enumerating_search_space():
    # Exact two-point inference should be independent of the configured bound.
    primitive = discover_affine_primitive(
        ((0, 0), (1, 1_000_000)),
        coefficient_bound=1_000_000,
    )
    assert primitive == AffinePrimitive(1_000_000, 0)
