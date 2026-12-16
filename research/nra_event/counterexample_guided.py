"""Counterexample-guided program synthesis over the NRA toy DSL.

The verifier here is an explicit oracle callback. In benchmarks it is a
procedural task generator, not a formal proof engine.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from research.nra_event.program_induction import SynthesisResult, synthesize

Example = tuple[Sequence[int], Sequence[int]]
Oracle = Callable[[Sequence[int]], Sequence[int]]


@dataclass(frozen=True)
class CEGISResult:
    synthesis: SynthesisResult
    rounds: int
    counterexamples: tuple[tuple[tuple[int, ...], tuple[int, ...]], ...]
    verified: bool


def synthesize_with_counterexamples(
    examples: Sequence[Example],
    verifier_inputs: Sequence[Sequence[int]],
    oracle: Oracle,
    max_depth: int = 3,
    max_rounds: int = 20,
) -> CEGISResult:
    """Refine a candidate with counterexamples from a finite verifier set."""
    if not examples:
        raise ValueError("at least one example is required")
    if max_rounds < 1:
        raise ValueError("max_rounds must be positive")

    constraints = [(tuple(x), tuple(y)) for x, y in examples]
    seen_inputs = {x for x, _ in constraints}
    counterexamples: list[tuple[tuple[int, ...], tuple[int, ...]]] = []
    last = synthesize(constraints, max_depth=max_depth)

    for round_number in range(1, max_rounds + 1):
        if last.program is None:
            return CEGISResult(last, round_number, tuple(counterexamples), False)

        mismatch = None
        for raw_input in verifier_inputs:
            x = tuple(raw_input)
            if x in seen_inputs:
                continue
            expected = tuple(oracle(x))
            if last.apply(x) != expected:
                mismatch = (x, expected)
                break

        if mismatch is None:
            return CEGISResult(last, round_number, tuple(counterexamples), True)

        counterexamples.append(mismatch)
        constraints.append(mismatch)
        seen_inputs.add(mismatch[0])
        last = synthesize(constraints, max_depth=max_depth)

    return CEGISResult(last, max_rounds, tuple(counterexamples), False)
