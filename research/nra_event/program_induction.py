"""Tiny enumerative program-induction research prototype.

This is deliberately a transparent symbolic baseline, not an AGI claim.
Programs are compositions of deterministic list operators; synthesis is
breadth-first over program length and checked against every training example.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from time import perf_counter
from typing import Callable, Sequence

Values = tuple[int, ...]
Operator = Callable[[Values], Values]


def _reverse(x: Values) -> Values:
    return x[::-1]


def _sort(x: Values) -> Values:
    return tuple(sorted(x))


def _rotate_left(x: Values) -> Values:
    return x[1:] + x[:1] if x else x


def _add_one(x: Values) -> Values:
    return tuple(v + 1 for v in x)


def _add_two(x: Values) -> Values:
    return tuple(v + 2 for v in x)


def _negate(x: Values) -> Values:
    return tuple(-v for v in x)


def _even(x: Values) -> Values:
    return tuple(v for v in x if v % 2 == 0)


def _odd(x: Values) -> Values:
    return tuple(v for v in x if v % 2 != 0)


def _unique(x: Values) -> Values:
    return tuple(dict.fromkeys(x))


OPERATORS: dict[str, Operator] = {
    "reverse": _reverse,
    "sort": _sort,
    "rotate_left": _rotate_left,
    "add_one": _add_one,
    "add_two": _add_two,
    "negate": _negate,
    "keep_even": _even,
    "keep_odd": _odd,
    "unique": _unique,
}


@dataclass(frozen=True)
class SynthesisResult:
    program: tuple[str, ...] | None
    programs_examined: int
    elapsed_ms: float

    def apply(self, values: Sequence[int]) -> Values:
        if self.program is None:
            raise ValueError("no program was synthesized")
        return execute(self.program, values)


def execute(program: Sequence[str], values: Sequence[int]) -> Values:
    state = tuple(values)
    for name in program:
        state = OPERATORS[name](state)
    return state


def synthesize(
    examples: Sequence[tuple[Sequence[int], Sequence[int]]],
    max_depth: int = 3,
) -> SynthesisResult:
    """Find the shortest operator sequence matching all supplied examples."""
    if not examples:
        raise ValueError("at least one example is required")
    if max_depth < 0:
        raise ValueError("max_depth must be non-negative")
    normalized = tuple((tuple(x), tuple(y)) for x, y in examples)
    names = tuple(OPERATORS)
    examined = 0
    started = perf_counter()

    if all(x == y for x, y in normalized):
        return SynthesisResult((), 0, (perf_counter() - started) * 1000)

    for depth in range(1, max_depth + 1):
        for candidate in product(names, repeat=depth):
            examined += 1
            if all(execute(candidate, x) == y for x, y in normalized):
                return SynthesisResult(
                    candidate, examined, (perf_counter() - started) * 1000
                )
    return SynthesisResult(None, examined, (perf_counter() - started) * 1000)
