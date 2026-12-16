"""Exact compact representations for cyclic and dihedral transformations.

This is a controlled algebraic benchmark, not a learned neural architecture.
It compares an affine-group representation with explicit permutations and
dense permutation matrices while preserving operation order exactly.
"""
from __future__ import annotations

from collections.abc import Sequence

Permutation = tuple[int, ...]
Affine = tuple[int, int]


def compose_affine(after: Affine, before: Affine, modulus: int) -> Affine:
    """Return after ∘ before for x -> sign*x + offset (mod modulus)."""
    after_sign, after_offset = after
    before_sign, before_offset = before
    return (
        after_sign * before_sign,
        (after_sign * before_offset + after_offset) % modulus,
    )


def dihedral_generators(modulus: int) -> tuple[Affine, Affine]:
    """Return rotation r(x)=x+1 and reflection s(x)=-x."""
    if modulus < 3:
        raise ValueError("modulus must be at least 3")
    return (1, 1), (-1, 0)


def affine_word(word: Sequence[int], modulus: int) -> Affine:
    """Compose a word of generators; 0=rotation, 1=reflection."""
    rotation, reflection = dihedral_generators(modulus)
    generators = (rotation, reflection)
    result: Affine = (1, 0)
    for symbol in word:
        if symbol not in (0, 1):
            raise ValueError("generator symbols must be 0 or 1")
        result = compose_affine(generators[symbol], result, modulus)
    return result


def affine_permutation(transform: Affine, modulus: int) -> Permutation:
    sign, offset = transform
    return tuple((sign * state + offset) % modulus for state in range(modulus))


def compose_permutations(after: Permutation, before: Permutation) -> Permutation:
    """Return after ∘ before."""
    if len(after) != len(before):
        raise ValueError("permutations must have equal size")
    return tuple(after[before[state]] for state in range(len(before)))


def permutation_word(word: Sequence[int], modulus: int) -> Permutation:
    rotation, reflection = dihedral_generators(modulus)
    generators = tuple(affine_permutation(g, modulus) for g in (rotation, reflection))
    result = tuple(range(modulus))
    for symbol in word:
        if symbol not in (0, 1):
            raise ValueError("generator symbols must be 0 or 1")
        result = compose_permutations(generators[symbol], result)
    return result


def _permutation_matrix(permutation: Permutation) -> tuple[tuple[int, ...], ...]:
    size = len(permutation)
    rows = [[0] * size for _ in range(size)]
    for source, destination in enumerate(permutation):
        rows[destination][source] = 1
    return tuple(tuple(row) for row in rows)


def _matmul(
    after: tuple[tuple[int, ...], ...],
    before: tuple[tuple[int, ...], ...],
) -> tuple[tuple[int, ...], ...]:
    size = len(after)
    return tuple(
        tuple(
            sum(after[row][k] * before[k][column] for k in range(size))
            for column in range(size)
        )
        for row in range(size)
    )


def dense_matrix_word(word: Sequence[int], modulus: int) -> tuple[tuple[int, ...], ...]:
    """Compose dense permutation matrices using exact integer arithmetic."""
    rotation, reflection = dihedral_generators(modulus)
    generators = tuple(_permutation_matrix(affine_permutation(g, modulus))
                       for g in (rotation, reflection))
    identity = tuple(
        tuple(1 if row == column else 0 for column in range(modulus))
        for row in range(modulus)
    )
    result = identity
    for symbol in word:
        if symbol not in (0, 1):
            raise ValueError("generator symbols must be 0 or 1")
        result = _matmul(generators[symbol], result)
    return result


def matrix_permutation(matrix: tuple[tuple[int, ...], ...]) -> Permutation:
    """Decode a permutation matrix into its source-to-destination mapping."""
    size = len(matrix)
    result = []
    for source in range(size):
        destinations = [row for row in range(size) if matrix[row][source] == 1]
        if len(destinations) != 1:
            raise ValueError("matrix is not a permutation matrix")
        result.append(destinations[0])
    return tuple(result)
