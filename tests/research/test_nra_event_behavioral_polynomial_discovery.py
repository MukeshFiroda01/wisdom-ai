import pytest

from research.nra_event.behavioral_polynomial_discovery import (
    PolynomialPrimitive,
    compose_polynomial_primitives,
    discover_polynomial_primitive,
    verify_polynomial_primitive,
)


def test_discovers_quadratic_and_cubic_from_observations():
    quadratic = discover_polynomial_primitive(
        ((-2, 15), (-1, 7), (0, 3), (2, 7), (4, 27)),
        max_degree=2,
    )
    assert quadratic == PolynomialPrimitive((3, -2, 2))
    cubic = discover_polynomial_primitive(
        tuple((x, 2 * x**3 - x**2 + 4 * x - 7) for x in (-2, -1, 0, 1, 2)),
        max_degree=3,
    )
    assert cubic == PolynomialPrimitive((-7, 4, -1, 2))


def test_requires_enough_distinct_observations_and_rejects_bad_fit():
    with pytest.raises(ValueError, match="max_degree"):
        discover_polynomial_primitive(((0, 1), (1, 2), (2, 5)), max_degree=3)
    with pytest.raises(ValueError, match="fits all"):
        discover_polynomial_primitive(
            ((-2, 16), (-1, 1), (0, 0), (1, 1), (2, 17)),
            max_degree=2,
        )


def test_rejects_fractional_coefficients_and_coefficient_overflow():
    with pytest.raises(ValueError, match="integer polynomial"):
        discover_polynomial_primitive(
            ((0, 0), (1, 1), (2, 3)), max_degree=2
        )
    with pytest.raises(ValueError, match="exceeds"):
        discover_polynomial_primitive(
            ((-1, 4), (0, 3), (1, 4)), max_degree=2, coefficient_bound=1
        )


def test_pipeline_composes_discovered_non_affine_primitives():
    square_plus_one = discover_polynomial_primitive(
        ((-2, 5), (-1, 2), (0, 1), (1, 2), (2, 5)), max_degree=2
    )
    double_plus_three = discover_polynomial_primitive(
        ((-2, -1), (-1, 1), (0, 3), (1, 5), (2, 7)), max_degree=1
    )
    pipeline = compose_polynomial_primitives(square_plus_one, double_plus_three)
    assert pipeline.primitives == (square_plus_one, double_plus_three)
    for x in range(-8, 9):
        assert pipeline(x) == 2 * (x * x + 1) + 3


def test_verification_and_input_validation_are_strict():
    primitive = PolynomialPrimitive((1, 0, 1))
    assert verify_polynomial_primitive(primitive, ((0, 1), (2, 5)))
    assert not verify_polynomial_primitive(primitive, ((3, 11),))
    with pytest.raises(TypeError, match="integer"):
        discover_polynomial_primitive(((False, 1), (1, 2)), max_degree=1)
    with pytest.raises(TypeError, match="integer"):
        primitive(True)
    with pytest.raises(ValueError, match="distinct"):
        discover_polynomial_primitive(((1, 2), (1, 2)), max_degree=0)


def test_exhaustive_small_quadratic_coefficients():
    inputs = (-2, -1, 0, 1, 2)
    for a in range(-2, 3):
        for b in range(-2, 3):
            for c in range(-2, 3):
                rows = tuple((x, a * x * x + b * x + c) for x in inputs)
                learned = discover_polynomial_primitive(rows, max_degree=2, coefficient_bound=2)
                expected = (c, b, a) if a else ((c, b) if b else (c,))
                assert learned == PolynomialPrimitive(expected)
