"""Infer compact modular affine transformations from black-box demonstrations.

The hypothesis family is deliberately explicit: x -> a*x+b (mod n).
The learner abstains unless exactly one candidate matches every demonstration.
This is a controlled representation-discovery baseline, not open-ended algebra
induction or a claim that arbitrary transformations are affine.
"""
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Sequence


@dataclass(frozen=True)
class ModularAffine:
    multiplier: int
    offset: int
    modulus: int

    def apply(self, state: int) -> int:
        return (self.multiplier * state + self.offset) % self.modulus


def discover_modular_affine(
    demonstrations: Sequence[tuple[int, int]],
    modulus: int,
) -> ModularAffine | None:
    """Return a unique exact affine hypothesis, or abstain.

    Inputs must be distinct valid states. Empty, malformed, inconsistent, or
    underdetermined demonstrations return None rather than guessing.
    """
    if modulus < 2 or not demonstrations:
        return None
    seen: dict[int, int] = {}
    for source, target in demonstrations:
        if not (0 <= source < modulus and 0 <= target < modulus):
            return None
        if source in seen and seen[source] != target:
            return None
        seen[source] = target
    candidates = [
        ModularAffine(a, b, modulus)
        for a in range(modulus)
        for b in range(modulus)
        if all((a * x + b) % modulus == y for x, y in seen.items())
    ]
    return candidates[0] if len(candidates) == 1 else None


def compose_modular_affine(
    after: ModularAffine, before: ModularAffine
) -> ModularAffine:
    """Return after ∘ before; both transforms must use the same modulus."""
    if after.modulus != before.modulus:
        raise ValueError("moduli must match")
    n = after.modulus
    return ModularAffine(
        (after.multiplier * before.multiplier) % n,
        (after.multiplier * before.offset + after.offset) % n,
        n,
    )


def discover_generators(
    demonstrations: Sequence[Sequence[tuple[int, int]]],
    modulus: int,
) -> tuple[ModularAffine, ...] | None:
    """Discover each generator independently; abstain if any is ambiguous."""
    models = []
    for samples in demonstrations:
        model = discover_modular_affine(samples, modulus)
        if model is None:
            return None
        models.append(model)
    return tuple(models)


def apply_word(
    generators: Sequence[ModularAffine], word: Sequence[int], state: int
) -> int:
    """Apply generator indices from left to right to a state."""
    current = state
    for symbol in word:
        if symbol < 0 or symbol >= len(generators):
            raise ValueError("unknown generator index")
        current = generators[symbol].apply(current)
    return current
