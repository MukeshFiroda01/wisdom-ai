"""Noise-tolerant Mealy learner using prefix-conditioned majority denoising.

The method estimates each observed prefix/event output from all training
episodes sharing that exact context, then delegates state merging to the
unchanged deterministic learner. It is deliberately a separate candidate:
it does not modify or silently replace the original learner.
"""
from __future__ import annotations

from collections import Counter
from typing import Sequence

from research.nra_event.stateful_primitives import (
    StatefulPrimitive,
    Trace,
    discover_stateful_primitive,
)


def prefix_majority_denoise(examples: Sequence[Trace]) -> tuple[tuple[tuple[int, ...], tuple[int, ...]], ...]:
    """Replace each prefix/event label by its training-set majority label.

    Ties are resolved by the smallest output symbol for deterministic
    behavior. Inputs are copied to immutable tuples; caller data is untouched.
    """
    normalized = []
    counts: dict[tuple[tuple[int, ...], int], Counter[int]] = {}
    for raw_events, raw_outputs in examples:
        events, outputs = tuple(int(x) for x in raw_events), tuple(int(y) for y in raw_outputs)
        if len(events) != len(outputs):
            raise ValueError("each event trace must have one output per event")
        normalized.append((events, outputs))
        prefix: tuple[int, ...] = ()
        for event, output in zip(events, outputs):
            counts.setdefault((prefix, event), Counter())[output] += 1
            prefix += (event,)

    denoised = []
    for events, outputs in normalized:
        prefix = ()
        corrected = []
        for event, _ in zip(events, outputs):
            votes = counts[(prefix, event)]
            maximum = max(votes.values())
            winner = min(symbol for symbol, count in votes.items() if count == maximum)
            corrected.append(winner)
            prefix += (event,)
        denoised.append((events, tuple(corrected)))
    return tuple(denoised)


def discover_noise_tolerant_primitive(
    examples: Sequence[Trace],
) -> StatefulPrimitive | None:
    """Learn after prefix-conditioned majority denoising.

    This is not a probabilistic state machine: denoising occurs before the
    original deterministic RPNI-style state merger. It can fail when a
    prefix/event context has too little support or its majority is wrong.
    """
    if not examples:
        return None
    denoised = prefix_majority_denoise(examples)
    return discover_stateful_primitive(denoised)
