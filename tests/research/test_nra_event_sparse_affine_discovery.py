from fractions import Fraction
from itertools import product

from research.nra_event.sparse_affine_discovery import discover_sparse_affine_map


def test_discovers_sparse_affine_map_from_raw_vector_demonstrations():
    examples = []
    for x in product(range(-1, 2), repeat=5):
        y = (3 + 2 * x[1] - x[4], -2 + 4 * x[0])
        examples.append((x, y))
    model = discover_sparse_affine_map(examples, max_features=2)
    assert model is not None
    assert model.apply((2, -1, 9, 3, 3)) == (Fraction(-2), Fraction(6))
    assert model.parameter_count <= 6
    assert model.multiply_add_count <= 4


def test_rejects_underdetermined_or_inconsistent_demonstrations():
    # All three candidate features are perfectly collinear in these examples.
    # Picking the first feature would be arbitrary, not identification.
    assert discover_sparse_affine_map(
        [((1, 2, 3), (4,)), ((2, 4, 6), (8,))],
        max_features=2,
    ) is None
    assert discover_sparse_affine_map(
        [((1, 0), (1,)), ((0, 1), (1,)), ((1, 1), (3,))],
        max_features=1,
    ) is None


def test_rejects_mismatched_dimensions():
    assert discover_sparse_affine_map(
        [((1, 2), (3,)), ((1,), (3,))],
        max_features=1,
    ) is None
