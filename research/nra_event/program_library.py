"""Discover reusable program primitives by compressing synthesized programs.

This is a deliberately small library-learning baseline. It learns from a
corpus of already-synthesized symbolic programs; it does not infer operators
from raw input/output data and does not claim semantic understanding.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Mapping, Sequence

Program = tuple[str, ...]
Library = dict[str, Program]


@dataclass(frozen=True)
class LibraryLearningResult:
    library: Library
    compressed_programs: tuple[Program, ...]
    original_token_count: int
    compressed_token_count: int

    @property
    def token_savings(self) -> int:
        return self.original_token_count - self.compressed_token_count


def _occurrences(program: Program, phrase: Program) -> int:
    if not phrase or len(phrase) > len(program):
        return 0
    count = 0
    i = 0
    while i <= len(program) - len(phrase):
        if program[i : i + len(phrase)] == phrase:
            count += 1
            i += len(phrase)
        else:
            i += 1
    return count


def _replace_non_overlapping(program: Program, phrase: Program, symbol: str) -> Program:
    result: list[str] = []
    i = 0
    while i < len(program):
        if program[i : i + len(phrase)] == phrase:
            result.append(symbol)
            i += len(phrase)
        else:
            result.append(program[i])
            i += 1
    return tuple(result)


def learn_library(
    programs: Sequence[Sequence[str]],
    *,
    min_frequency: int = 2,
    max_primitive_length: int = 4,
    max_primitives: int = 16,
    allow_nested_primitives: bool = True,
) -> LibraryLearningResult:
    """Extract repeated contiguous subprograms with positive description savings.

    A candidate's estimated net savings is:
        occurrences * (phrase_length - 1) - phrase_length

    The second term charges the library definition for its body. Candidates
    are selected deterministically by savings, frequency, length, then name.
    """
    if min_frequency < 2:
        raise ValueError("min_frequency must be at least 2")
    if max_primitive_length < 2:
        raise ValueError("max_primitive_length must be at least 2")
    if max_primitives < 0:
        raise ValueError("max_primitives must be non-negative")

    compressed = [tuple(p) for p in programs]
    original_count = sum(map(len, compressed))
    library: Library = {}

    for index in range(max_primitives):
        counts: Counter[Program] = Counter()
        for program in compressed:
            # Count non-overlapping occurrences per program so overlapping
            # windows do not inflate the apparent value of an abstraction.
            seen: set[Program] = set()
            for start in range(len(program)):
                for size in range(2, min(max_primitive_length, len(program) - start) + 1):
                    phrase = program[start : start + size]
                    if not allow_nested_primitives and any(token in library for token in phrase):
                        continue
                    if phrase not in seen:
                        counts[phrase] += _occurrences(program, phrase)
                        seen.add(phrase)

        candidates = []
        for phrase, frequency in counts.items():
            if frequency < min_frequency:
                continue
            savings = frequency * (len(phrase) - 1) - len(phrase)
            if savings > 0:
                candidates.append((savings, frequency, len(phrase), phrase))

        if not candidates:
            break

        # Deterministic tie-breaking: greatest savings/frequency/length,
        # then lexicographically smallest phrase.
        best = sorted(
            candidates,
            key=lambda item: (-item[0], -item[1], -item[2], item[3]),
        )[0][3]
        symbol = f"learned_{index + 1}"
        library[symbol] = best
        compressed = [
            _replace_non_overlapping(program, best, symbol)
            for program in compressed
        ]

    compressed_tuple = tuple(compressed)
    return LibraryLearningResult(
        library=library,
        compressed_programs=compressed_tuple,
        original_token_count=original_count,
        compressed_token_count=sum(map(len, compressed_tuple))
        + sum(map(len, library.values())),
    )


def expand_program(program: Sequence[str], library: Mapping[str, Sequence[str]]) -> Program:
    """Expand learned symbols to base operators, rejecting cyclic definitions."""
    def expand_symbol(symbol: str, stack: tuple[str, ...]) -> Program:
        if symbol not in library:
            return (symbol,)
        if symbol in stack:
            raise ValueError(f"cyclic library definition: {' -> '.join(stack + (symbol,))}")
        expanded: list[str] = []
        for token in library[symbol]:
            expanded.extend(expand_symbol(token, stack + (symbol,)))
        return tuple(expanded)

    result: list[str] = []
    for token in program:
        result.extend(expand_symbol(token, ()))
    return tuple(result)



def compress_program(program: Sequence[str], library: Mapping[str, Sequence[str]]) -> Program:
    """Encode a base program using the longest matching learned definition."""
    base = tuple(program)
    expanded = {
        symbol: expand_program((symbol,), library)
        for symbol in library
    }
    ordered = sorted(expanded.items(), key=lambda item: (-len(item[1]), item[0]))
    result: list[str] = []
    i = 0
    while i < len(base):
        match = next(
            ((symbol, phrase) for symbol, phrase in ordered
             if base[i : i + len(phrase)] == phrase),
            None,
        )
        if match is None:
            result.append(base[i])
            i += 1
        else:
            symbol, phrase = match
            result.append(symbol)
            i += len(phrase)
    return tuple(result)
