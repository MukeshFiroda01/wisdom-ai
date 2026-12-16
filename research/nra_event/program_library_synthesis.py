"""Program synthesis that can reuse a learned primitive library."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from time import perf_counter
from typing import Mapping, Sequence

from research.nra_event.program_induction import OPERATORS, Values
from research.nra_event.program_library import expand_program


@dataclass(frozen=True)
class LibrarySynthesisResult:
    program: tuple[str, ...] | None
    programs_examined: int
    elapsed_ms: float
    expanded_operator_count: int

    def apply(
        self,
        values: Sequence[int],
        library: Mapping[str, Sequence[str]],
    ) -> Values:
        if self.program is None:
            raise ValueError("no program was synthesized")
        expanded = expand_program(self.program, library)
        state = tuple(values)
        for name in expanded:
            state = OPERATORS[name](state)
        return state


def synthesize_with_library(
    examples: Sequence[tuple[Sequence[int], Sequence[int]]],
    library: Mapping[str, Sequence[str]],
    *,
    max_depth: int = 3,
) -> LibrarySynthesisResult:
    """Search over base operators plus reusable learned macro-primitives.

    Search depth counts selected vocabulary symbols, not expanded base
    operations. Returned programs are executable through the result's apply.
    """
    if not examples:
        raise ValueError("at least one example is required")
    if max_depth < 0:
        raise ValueError("max_depth must be non-negative")

    if set(library).intersection(OPERATORS):
        raise ValueError("library symbols cannot shadow base operators")
    for symbol in library:
        expanded_definition = expand_program((symbol,), library)
        if any(name not in OPERATORS for name in expanded_definition):
            raise ValueError(f"library symbol {symbol!r} contains an unknown operator")

    normalized = tuple((tuple(x), tuple(y)) for x, y in examples)
    names = tuple(OPERATORS) + tuple(sorted(library))
    started = perf_counter()
    examined = 0

    if all(x == y for x, y in normalized):
        return LibrarySynthesisResult((), 0, (perf_counter() - started) * 1000, 0)

    def run(program: Sequence[str], values: Sequence[int]) -> Values:
        expanded = expand_program(program, library)
        state = tuple(values)
        for name in expanded:
            if name not in OPERATORS:
                raise ValueError(f"unknown base operator: {name}")
            state = OPERATORS[name](state)
        return state

    for depth in range(1, max_depth + 1):
        for candidate in product(names, repeat=depth):
            examined += 1
            if all(run(candidate, x) == y for x, y in normalized):
                expanded_count = len(expand_program(candidate, library))
                return LibrarySynthesisResult(
                    candidate,
                    examined,
                    (perf_counter() - started) * 1000,
                    expanded_count,
                )

    return LibrarySynthesisResult(
        None, examined, (perf_counter() - started) * 1000, 0
    )
