"""Leakage-resistant input sequence splits for stateful benchmark variants.

The original G6 IID evaluation samples with replacement and remains unchanged.
This helper creates an additional strict unseen-sequence evaluation protocol.
"""
from __future__ import annotations

import random


def sample_disjoint_sequences(
    rng: random.Random,
    *,
    train_count: int,
    test_count: int,
    sequence_length: int,
    alphabet_size: int,
) -> tuple[list[tuple[int, ...]], list[tuple[int, ...]]]:
    """Return unique train/test sequences with no cross-split overlap.

    Counts and dimensions are deliberately restricted to plain integers:
    bool is an int subclass in Python, but accepting True as a count or
    alphabet size silently turns malformed experiment configuration into a
    one-item request.
    """
    if not isinstance(rng, random.Random):
        raise TypeError("rng must be an instance of random.Random")

    parameters = {
        "train_count": train_count,
        "test_count": test_count,
        "sequence_length": sequence_length,
        "alphabet_size": alphabet_size,
    }
    invalid = [name for name, value in parameters.items() if type(value) is not int]
    if invalid:
        raise TypeError(f"{', '.join(invalid)} must be integers (bool is not accepted)")

    if min(parameters.values()) < 1:
        raise ValueError("counts, sequence length, and alphabet size must be positive")

    capacity = alphabet_size ** sequence_length
    requested = train_count + test_count
    if requested > capacity:
        raise ValueError(
            f"cannot draw {requested} unique sequences from a space of {capacity}"
        )

    selected: set[tuple[int, ...]] = set()
    ordered: list[tuple[int, ...]] = []
    while len(ordered) < requested:
        candidate = tuple(rng.randrange(alphabet_size) for _ in range(sequence_length))
        if candidate not in selected:
            selected.add(candidate)
            ordered.append(candidate)
    return ordered[:train_count], ordered[train_count:]
