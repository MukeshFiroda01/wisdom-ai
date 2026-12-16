"""Bounded exact identity discovery over finite black-box transformation systems."""
from __future__ import annotations
from collections.abc import Callable, Sequence
from dataclasses import dataclass
Word = tuple[int, ...]
Oracle = Callable[[Word, int], int]

@dataclass(frozen=True)
class IdentityClass:
    representative: Word
    equivalent_words: tuple[Word, ...]

@dataclass(frozen=True)
class DiscoveryResult:
    classes: tuple[IdentityClass, ...]
    word_count: int
    oracle_queries: int
    exhaustive_queries: int
    @property
    def relations(self) -> tuple[tuple[Word, Word], ...]:
        return tuple((g.representative, w) for g in self.classes for w in g.equivalent_words)

def enumerate_words(alphabet_size: int, max_word_length: int) -> tuple[Word, ...]:
    if alphabet_size < 1 or max_word_length < 0:
        raise ValueError("invalid alphabet size or maximum word length")
    words, frontier = [()], [()]
    for _ in range(max_word_length):
        frontier = [p + (s,) for p in frontier for s in range(alphabet_size)]
        words.extend(frontier)
    return tuple(words)

def discover_transformation_identities(oracle: Oracle, *, alphabet_size: int, state_count: int, max_word_length: int) -> DiscoveryResult:
    """Compare candidate words against representatives, stopping at first witness."""
    if state_count < 1:
        raise ValueError("state_count must be positive")
    words = enumerate_words(alphabet_size, max_word_length)
    cache: dict[tuple[Word, int], int] = {}
    def ask(word: Word, state: int) -> int:
        key = (word, state)
        if key not in cache:
            output = oracle(word, state)
            if not 0 <= output < state_count:
                raise ValueError("oracle output outside finite domain")
            cache[key] = output
        return cache[key]
    reps: list[Word] = []
    members: dict[Word, list[Word]] = {}
    for candidate in words:
        match = None
        for rep in reps:
            for state in range(state_count):
                if ask(candidate, state) != ask(rep, state):
                    break
            else:
                match = rep
                break
        if match is None:
            reps.append(candidate)
            members[candidate] = []
        elif candidate != match:
            members[match].append(candidate)
    groups = tuple(IdentityClass(r, tuple(members[r])) for r in reps)
    return DiscoveryResult(groups, len(words), len(cache), len(words) * state_count)

def make_word_oracle(generators: Sequence[Sequence[int]]) -> Oracle:
    if not generators:
        raise ValueError("at least one generator required")
    n = len(generators[0])
    if n < 1 or any(len(g) != n for g in generators):
        raise ValueError("generators must share a nonempty domain")
    if any(any(not 0 <= y < n for y in g) for g in generators):
        raise ValueError("generator output outside domain")
    def oracle(word: Word, state: int) -> int:
        x = state
        for symbol in word:
            if not 0 <= symbol < len(generators):
                raise ValueError("unknown generator")
            x = generators[symbol][x]
        return x
    return oracle

def discover_via_generator_tables(oracle: Oracle, *, alphabet_size: int, state_count: int, max_word_length: int) -> DiscoveryResult:
    """Reconstruct complete finite generator maps, then compose words locally."""
    if alphabet_size < 1 or state_count < 1 or max_word_length < 0:
        raise ValueError("invalid alphabet size, state count, or maximum word length")
    tables=[]
    queries=0
    for symbol in range(alphabet_size):
        table=[]
        for state in range(state_count):
            output=oracle((symbol,), state)
            if not 0 <= output < state_count:
                raise ValueError("oracle output outside finite domain")
            table.append(output)
            queries += 1
        tables.append(tuple(table))
    words=enumerate_words(alphabet_size,max_word_length)
    classes: dict[tuple[int,...], list[Word]] = {}
    for word in words:
        mapping=[]
        for initial in range(state_count):
            state=initial
            for symbol in word:
                state=tables[symbol][state]
            mapping.append(state)
        classes.setdefault(tuple(mapping),[]).append(word)
    groups=tuple(IdentityClass(members[0],tuple(members[1:])) for members in classes.values())
    return DiscoveryResult(groups,len(words),queries,len(words)*state_count)
