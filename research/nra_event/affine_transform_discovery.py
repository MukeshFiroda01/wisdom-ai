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

    def __post_init__(self) -> None:
        for name, value in (
            ("multiplier", self.multiplier),
            ("offset", self.offset),
            ("modulus", self.modulus),
        ):
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{name} must be an integer")
        if self.modulus < 2:
            raise ValueError("modulus must be at least 2")
        object.__setattr__(self, "multiplier", self.multiplier % self.modulus)
        object.__setattr__(self, "offset", self.offset % self.modulus)

    def apply(self, state: int) -> int:
        if (
            isinstance(state, bool) or not isinstance(state, int)
            or not 0 <= state < self.modulus
        ):
            raise ValueError("state must be an integer within the modulus")
        return (self.multiplier * state + self.offset) % self.modulus


def discover_modular_affine(
    demonstrations: Sequence[tuple[int, int]],
    modulus: int,
) -> ModularAffine | None:
    """Return a unique exact affine hypothesis, or abstain.

    Demonstrations must be integer pairs with distinct valid source states.
    Empty, malformed, inconsistent, or underdetermined inputs return None.
    """
    if isinstance(modulus, bool) or not isinstance(modulus, int) or modulus < 2:
        return None
    if (
        not isinstance(demonstrations, Sequence)
        or isinstance(demonstrations, (str, bytes, bytearray))
        or len(demonstrations) == 0
    ):
        return None
    seen: dict[int, int] = {}
    try:
        for pair in demonstrations:
            if not isinstance(pair, (tuple, list)) or len(pair) != 2:
                return None
            source, target = pair
            if (
                isinstance(source, bool) or not isinstance(source, int)
                or isinstance(target, bool) or not isinstance(target, int)
            ):
                return None
            if not (0 <= source < modulus and 0 <= target < modulus):
                return None
            if source in seen:
                return None
            seen[source] = target
    except (TypeError, ValueError):
        return None
    candidates = [
        ModularAffine(a, b, modulus)
        for a in range(modulus)
        for b in range(modulus)
        if all((a * x + b) % modulus == y for x, y in seen.items())
    ]
    return candidates[0] if len(candidates) == 1 else None



def discover_validated_modular_affine(
    demonstrations: Sequence[tuple[int, int]],
    validation: Sequence[tuple[int, int]],
    modulus: int,
) -> ModularAffine | None:
    """Return a unique affine fit only when disjoint holdout pairs confirm it.

    Validation source states must be nonempty, valid, unique, and disjoint
    from training source states. A failed or malformed holdout causes abstention.
    """
    model = discover_modular_affine(demonstrations, modulus)
    if model is None:
        return None
    if (
        not isinstance(validation, Sequence)
        or isinstance(validation, (str, bytes, bytearray))
        or len(validation) == 0
    ):
        return None
    training_states = {source for source, _ in demonstrations}
    validation_states: set[int] = set()
    for pair in validation:
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            return None
        source, target = pair
        if (
            isinstance(source, bool) or not isinstance(source, int)
            or isinstance(target, bool) or not isinstance(target, int)
            or not 0 <= source < modulus
            or not 0 <= target < modulus
            or source in training_states
            or source in validation_states
        ):
            return None
        validation_states.add(source)
        if model.apply(source) != target:
            return None
    return model

def compose_modular_affine(
    after: ModularAffine, before: ModularAffine
) -> ModularAffine:
    """Return after ∘ before; both transforms must use the same modulus."""
    if not isinstance(after, ModularAffine) or not isinstance(before, ModularAffine):
        raise ValueError("after and before must be ModularAffine instances")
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
    if (
        not isinstance(demonstrations, Sequence)
        or isinstance(demonstrations, (str, bytes, bytearray))
        or len(demonstrations) == 0
    ):
        return None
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
    if (
        not isinstance(generators, Sequence)
        or isinstance(generators, (str, bytes, bytearray))
        or not generators
        or any(not isinstance(generator, ModularAffine) for generator in generators)
    ):
        raise ValueError("generators must be a nonempty sequence of ModularAffine instances")
    if len({generator.modulus for generator in generators}) != 1:
        raise ValueError("all generators must use the same modulus")
    if (
        isinstance(state, bool) or not isinstance(state, int)
        or not 0 <= state < generators[0].modulus
    ):
        raise ValueError("state must be an integer within the generator modulus")
    if not isinstance(word, Sequence) or isinstance(word, (str, bytes, bytearray)):
        raise ValueError("word must be a sequence of generator indices")
    current = state
    for symbol in word:
        if (
            isinstance(symbol, bool) or not isinstance(symbol, int)
            or symbol < 0 or symbol >= len(generators)
        ):
            raise ValueError("unknown generator index")
        current = generators[symbol].apply(current)
    return current
