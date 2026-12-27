"""Suffix-context majority denoising for noisy Mealy demonstrations.

Unlike exact-prefix aggregation, this pools outputs for the same current
input and a bounded suffix of recent inputs. It is a diagnostic family, not a
claim that suffixes identify hidden machine state.
"""
from __future__ import annotations

from collections import Counter
from numbers import Integral
from typing import Sequence

from research.nra_event.stateful_edsm import EDSMMealy, discover_edsm_mealy
from research.nra_event.stateful_primitives import Trace


def suffix_majority_denoise(
    examples: Sequence[Trace], *, context_length: int
) -> tuple[tuple[tuple[int, ...], tuple[int, ...]], ...]:
    if type(context_length) is not int or context_length < 0:
        raise ValueError("context_length must be a non-negative integer")
    normalized = []
    counts: dict[tuple[tuple[int, ...], int], Counter[int]] = {}
    for raw_events, raw_outputs in examples:
        raw_event_values = tuple(raw_events)
        raw_output_values = tuple(raw_outputs)
        if any(
            isinstance(value, bool) or not isinstance(value, Integral)
            for value in (*raw_event_values, *raw_output_values)
        ):
            raise ValueError("event and output symbols must be integers, not coerced values")
        events = tuple(int(x) for x in raw_event_values)
        outputs = tuple(int(y) for y in raw_output_values)
        if len(events) != len(outputs):
            raise ValueError("each event trace must have one output per event")
        normalized.append((events, outputs))
        for index, (event, output) in enumerate(zip(events, outputs)):
            suffix = events[max(0, index - context_length):index]
            counts.setdefault((suffix, event), Counter())[output] += 1

    denoised = []
    for events, outputs in normalized:
        corrected = []
        for index, event in enumerate(events):
            suffix = events[max(0, index - context_length):index]
            votes = counts[(suffix, event)]
            maximum = max(votes.values())
            corrected.append(min(symbol for symbol, count in votes.items() if count == maximum))
        denoised.append((events, tuple(corrected)))
    return tuple(denoised)


def discover_suffix_denoised_edsm(
    examples: Sequence[Trace], *, context_length: int
) -> EDSMMealy | None:
    if not examples:
        return None
    return discover_edsm_mealy(
        suffix_majority_denoise(examples, context_length=context_length)
    )
