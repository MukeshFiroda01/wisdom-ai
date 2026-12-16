from research.nra_event.noncommutative_transforms import (
    affine_permutation,
    affine_word,
    compose_affine,
    dense_matrix_word,
    matrix_permutation,
    permutation_word,
)


def test_dihedral_generators_do_not_commute():
    rotation_then_reflection = affine_word((0, 1), 7)
    reflection_then_rotation = affine_word((1, 0), 7)
    assert rotation_then_reflection != reflection_then_rotation
    assert affine_permutation(rotation_then_reflection, 7) != affine_permutation(
        reflection_then_rotation, 7
    )


def test_affine_permutation_and_dense_matrix_agree():
    words = ((0,), (1,), (0, 1), (1, 0), (0, 0, 1, 0, 1, 1))
    for modulus in (3, 5, 11):
        for word in words:
            expected = affine_permutation(affine_word(word, modulus), modulus)
            assert permutation_word(word, modulus) == expected
            assert matrix_permutation(dense_matrix_word(word, modulus)) == expected


def test_affine_composition_is_associative_but_not_commutative():
    r, s = (1, 1), (-1, 0)
    left = compose_affine(compose_affine(r, s, 9), r, 9)
    right = compose_affine(r, compose_affine(s, r, 9), 9)
    assert left == right
    assert compose_affine(r, s, 9) != compose_affine(s, r, 9)


def test_invalid_modulus_and_symbols_are_rejected():
    import pytest

    with pytest.raises(ValueError):
        affine_word((), 2)
    with pytest.raises(ValueError):
        affine_word((2,), 5)
    with pytest.raises(ValueError):
        permutation_word((2,), 5)
