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
    current = state
    for symbol in word:
        if (
            isinstance(symbol, bool) or not isinstance(symbol, int)
            or symbol < 0 or symbol >= len(generators)
        ):
            raise ValueError("unknown generator index")
        current = generators[symbol].apply(current)
    return current
