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


def hierarchical_suffix_denoise(
    examples: Sequence[Trace], *, context_length: int, prior_strength: float = 4.0
) -> tuple[tuple[tuple[int, ...], tuple[int, ...]], ...]:
    """Denoise with a hierarchical Dirichlet backoff over shorter suffixes.

    Only contexts with conflicting observed output labels are shrunk toward
    their immediate shorter-suffix parent. A context with one observed label
    remains unchanged, avoiding the systematic clean-label bias of unconditional
    smoothing. This remains a bounded diagnostic, not a claim that suffixes
    identify hidden machine state.
    """
    import math

    if type(context_length) is not int or context_length < 0:
        raise ValueError("context_length must be a non-negative integer")
    if isinstance(prior_strength, bool) or not isinstance(prior_strength, (int, float)):
        raise ValueError("prior_strength must be a finite positive number")
    strength = float(prior_strength)
    if not math.isfinite(strength) or strength <= 0:
        raise ValueError("prior_strength must be a finite positive number")

    normalized = []
    counts: dict[tuple[tuple[int, ...], int], Counter[int]] = {}
    output_symbols: set[int] = set()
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
        output_symbols.update(outputs)
        for index, (event, output) in enumerate(zip(events, outputs)):
            maximum_context = min(context_length, index)
            for length in range(maximum_context + 1):
                suffix = events[index - length:index]
                counts.setdefault((suffix, event), Counter())[output] += 1

    if not normalized:
        return ()
    symbols = tuple(sorted(output_symbols))
    if not symbols:
        return tuple((events, outputs) for events, outputs in normalized)

    posterior_cache: dict[tuple[tuple[int, ...], int], dict[int, float]] = {}

    def distribution(key: tuple[tuple[int, ...], int]) -> dict[int, float]:
        cached = posterior_cache.get(key)
        if cached is not None:
            return cached
        suffix, event = key
        local = counts.get(key, Counter())
        if len(local) <= 1:
            observed = next(iter(local)) if local else None
            result = {
                symbol: float(symbol == observed) for symbol in symbols
            }
        elif not suffix:
            total = sum(local.values()) + strength * len(symbols)
            result = {
                symbol: (local.get(symbol, 0) + strength) / total
                for symbol in symbols
            }
        else:
            parent_key = (suffix[1:], event)
            parent = distribution(parent_key)
            total = sum(local.values()) + strength
            result = {
                symbol: (local.get(symbol, 0) + strength * parent[symbol]) / total
                for symbol in symbols
            }
        posterior_cache[key] = result
        return result

    denoised = []
    for events, outputs in normalized:
        corrected = []
        for index, _ in enumerate(outputs):
            suffix = events[max(0, index - context_length):index]
            probabilities = distribution((suffix, events[index]))
            corrected.append(min(symbol for symbol in symbols
                                  if probabilities[symbol] == max(probabilities.values())))
        denoised.append((events, tuple(corrected)))
    return tuple(denoised)


def discover_hierarchical_suffix_denoised_edsm(
    examples: Sequence[Trace], *, context_length: int, prior_strength: float = 4.0
) -> EDSMMealy | None:
    if not examples:
        return None
    cleaned = hierarchical_suffix_denoise(
        examples, context_length=context_length, prior_strength=prior_strength
    )
    return discover_edsm_mealy(cleaned)
