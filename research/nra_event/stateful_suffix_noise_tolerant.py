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

    def distribution(
        key: tuple[tuple[int, ...], int],
        *,
        excluded_output: int,
        excluded_keys: frozenset[tuple[tuple[int, ...], int]],
    ) -> dict[int, float]:
        """Estimate a context posterior without allowing its target label to vote for itself."""
        suffix, event = key
        observed = counts.get(key, Counter())
        if len(observed) <= 1:
            if observed:
                only = next(iter(observed))
                return {symbol: float(symbol == only) for symbol in symbols}
            if suffix:
                return distribution(
                    (suffix[1:], event),
                    excluded_output=excluded_output,
                    excluded_keys=excluded_keys,
                )
            return {symbol: 1.0 / len(symbols) for symbol in symbols}

        local = observed.copy()
        if key in excluded_keys and local.get(excluded_output, 0) > 0:
            local[excluded_output] -= 1
            if local[excluded_output] == 0:
                del local[excluded_output]

        if not local:
            if suffix:
                return distribution(
                    (suffix[1:], event),
                    excluded_output=excluded_output,
                    excluded_keys=excluded_keys,
                )
            return {symbol: 1.0 / len(symbols) for symbol in symbols}
        if len(local) == 1:
            only = next(iter(local))
            return {symbol: float(symbol == only) for symbol in symbols}

        if suffix:
            parent = distribution(
                (suffix[1:], event),
                excluded_output=excluded_output,
                excluded_keys=excluded_keys,
            )
            total = sum(local.values()) + strength
            return {
                symbol: (local.get(symbol, 0) + strength * parent[symbol]) / total
                for symbol in symbols
            }

        total = sum(local.values()) + strength * len(symbols)
        return {
            symbol: (local.get(symbol, 0) + strength) / total
            for symbol in symbols
        }

    denoised = []
    for events, outputs in normalized:
        corrected = []
        for index, _ in enumerate(outputs):
            suffix = events[max(0, index - context_length):index]
            exclusion_path = frozenset(
                (suffix[offset:], events[index])
                for offset in range(len(suffix) + 1)
            )
            probabilities = distribution(
                (suffix, events[index]),
                excluded_output=outputs[index],
                excluded_keys=exclusion_path,
            )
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


def hierarchical_suffix_denoise_leave_one_out(
    examples: Sequence[Trace], *, context_length: int, prior_strength: float = 4.0
) -> tuple[tuple[tuple[int, ...], tuple[int, ...]], ...]:
    """Always back off through shorter suffixes using leave-one-out counts.

    Unlike the conservative hierarchical denoiser, this variant does not
    treat a singleton context as perfectly reliable. The current observation
    is removed from every suffix level before prediction, so an isolated noisy
    label can be corrected by evidence from its parent context. It can also
    overwrite a genuine rare exception, so it requires clean/noisy evaluation.
    """
    import math

    if type(context_length) is not int or context_length < 0:
        raise ValueError("context_length must be a non-negative integer")
    if isinstance(prior_strength, bool) or not isinstance(prior_strength, (int, float)):
        raise ValueError("prior_strength must be a finite positive number")
    strength = float(prior_strength)
    if not math.isfinite(strength) or strength <= 0:
        raise ValueError("prior_strength must be a finite positive number")

    normalized: list[tuple[tuple[int, ...], tuple[int, ...]]] = []
    counts: dict[tuple[tuple[int, ...], int], Counter[int]] = {}
    output_symbols: set[int] = set()
    for raw_events, raw_outputs in examples:
        raw_event_values, raw_output_values = tuple(raw_events), tuple(raw_outputs)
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
            for length in range(min(context_length, index) + 1):
                suffix = events[index - length:index]
                counts.setdefault((suffix, event), Counter())[output] += 1

    if not normalized:
        return ()
    symbols = tuple(sorted(output_symbols))
    if not symbols:
        return tuple((events, outputs) for events, outputs in normalized)

    def posterior(
        suffix: tuple[int, ...], event: int, target_output: int
    ) -> dict[int, float]:
        local = counts.get((suffix, event), Counter()).copy()
        if local.get(target_output, 0):
            local[target_output] -= 1
            if local[target_output] == 0:
                del local[target_output]
        if suffix:
            parent = posterior(suffix[1:], event, target_output)
        else:
            parent = {symbol: 1.0 / len(symbols) for symbol in symbols}
        total = sum(local.values()) + strength
        return {
            symbol: (local.get(symbol, 0) + strength * parent[symbol]) / total
            for symbol in symbols
        }

    denoised = []
    for events, outputs in normalized:
        corrected = []
        for index, target_output in enumerate(outputs):
            suffix = events[max(0, index - context_length):index]
            probabilities = posterior(suffix, events[index], target_output)
            maximum = max(probabilities.values())
            corrected.append(min(symbol for symbol in symbols if probabilities[symbol] == maximum))
        denoised.append((events, tuple(corrected)))
    return tuple(denoised)


def discover_hierarchical_suffix_leave_one_out_edsm(
    examples: Sequence[Trace], *, context_length: int, prior_strength: float = 4.0
) -> EDSMMealy | None:
    if not examples:
        return None
    cleaned = hierarchical_suffix_denoise_leave_one_out(
        examples, context_length=context_length, prior_strength=prior_strength
    )
    return discover_edsm_mealy(cleaned)


def hierarchical_suffix_denoise_selective_with_diagnostics(
    examples: Sequence[Trace], *, context_length: int, prior_strength: float = 4.0,
    min_alternative_support: int = 2, min_parent_confidence: float = 0.90,
) -> tuple[
    tuple[tuple[tuple[int, ...], tuple[int, ...]], ...],
    dict[str, int],
]:
    """Return selectively denoised traces and explicit correction/abstention counts.

    A trace contributes at most one vote to a context/output pair. If the same
    context has conflicting outputs within one trace, that trace contributes
    no vote for that context. The target trace is excluded at every suffix
    level before correction, preventing repeated positions or self-evidence
    from masquerading as independent support. Singleton/ambiguous contexts
    are preserved and counted as no-correction abstentions.
    """
    import math

    if type(context_length) is not int or context_length < 0:
        raise ValueError("context_length must be a non-negative integer")
    if isinstance(prior_strength, bool) or not isinstance(prior_strength, (int, float)):
        raise ValueError("prior_strength must be a finite positive number")
    strength = float(prior_strength)
    if not math.isfinite(strength) or strength <= 0:
        raise ValueError("prior_strength must be a finite positive number")
    if type(min_alternative_support) is not int or min_alternative_support < 1:
        raise ValueError("min_alternative_support must be a positive integer")
    if isinstance(min_parent_confidence, bool) or not isinstance(min_parent_confidence, (int, float)):
        raise ValueError("min_parent_confidence must be in [0.5, 1]")
    confidence = float(min_parent_confidence)
    if not math.isfinite(confidence) or not 0.5 <= confidence <= 1.0:
        raise ValueError("min_parent_confidence must be in [0.5, 1]")

    diagnostics = {
        "total_positions": 0,
        "corrected_positions": 0,
        "singleton_or_unambiguous_context_abstentions": 0,
        "insufficient_independent_support_abstentions": 0,
        "parent_confidence_abstentions": 0,
        "already_agreed_no_correction": 0,
    }
    normalized: list[tuple[tuple[int, ...], tuple[int, ...]]] = []
    trace_votes: list[dict[tuple[tuple[int, ...], int], int]] = []
    counts: dict[tuple[tuple[int, ...], int], Counter[int]] = {}
    symbols: set[int] = set()
    for raw_events, raw_outputs in examples:
        event_values, output_values = tuple(raw_events), tuple(raw_outputs)
        if any(isinstance(v, bool) or not isinstance(v, Integral)
               for v in (*event_values, *output_values)):
            raise ValueError("event and output symbols must be integers, not coerced values")
        events, outputs = tuple(map(int, event_values)), tuple(map(int, output_values))
        if len(events) != len(outputs):
            raise ValueError("each event trace must have one output per event")
        normalized.append((events, outputs))
        symbols.update(outputs)
        within_trace: dict[tuple[tuple[int, ...], int], set[int]] = {}
        for index, output in enumerate(outputs):
            event = events[index]
            for length in range(min(context_length, index) + 1):
                suffix = events[index-length:index]
                within_trace.setdefault((suffix, event), set()).add(output)
        votes = {
            key: next(iter(labels))
            for key, labels in within_trace.items()
            if len(labels) == 1
        }
        trace_votes.append(votes)
        for key, output in votes.items():
            counts.setdefault(key, Counter())[output] += 1

    diagnostics["total_positions"] = sum(len(outputs) for _, outputs in normalized)
    if not normalized or not symbols:
        return tuple((events, outputs) for events, outputs in normalized), diagnostics
    alphabet = tuple(sorted(symbols))

    def parent_distribution(
        suffix: tuple[int, ...], event: int, excluded_trace: int
    ) -> dict[int, float]:
        key = (suffix, event)
        observed = counts.get(key, Counter()).copy()
        excluded = trace_votes[excluded_trace].get(key)
        if excluded is not None:
            observed[excluded] -= 1
            if observed[excluded] <= 0:
                del observed[excluded]
        if suffix and sum(observed.values()) < min_alternative_support:
            return parent_distribution(suffix[1:], event, excluded_trace)
        if not suffix:
            total = sum(observed.values()) + strength * len(alphabet)
            return {
                symbol: (observed.get(symbol, 0) + strength) / total
                for symbol in alphabet
            }
        parent = parent_distribution(suffix[1:], event, excluded_trace)
        total = sum(observed.values()) + strength
        return {
            symbol: (observed.get(symbol, 0) + strength * parent[symbol]) / total
            for symbol in alphabet
        }

    denoised = []
    for trace_index, (events, outputs) in enumerate(normalized):
        corrected = []
        for index, target in enumerate(outputs):
            suffix = events[max(0, index-context_length):index]
            key = (suffix, events[index])
            full_context = counts.get(key, Counter())
            if len(full_context) <= 1:
                diagnostics["singleton_or_unambiguous_context_abstentions"] += 1
                corrected.append(target)
                continue
            local = full_context.copy()
            excluded = trace_votes[trace_index].get(key)
            if excluded is not None:
                local[excluded] -= 1
                if local[excluded] <= 0:
                    del local[excluded]
            if not local:
                diagnostics["insufficient_independent_support_abstentions"] += 1
                corrected.append(target)
                continue
            alternative, support = min(
                local.items(), key=lambda item: (-item[1], item[0])
            )
            if alternative == target:
                diagnostics["already_agreed_no_correction"] += 1
                corrected.append(target)
                continue
            if support < min_alternative_support:
                diagnostics["insufficient_independent_support_abstentions"] += 1
                corrected.append(target)
                continue
            parent_suffix = suffix[1:] if suffix else ()
            parent = parent_distribution(parent_suffix, events[index], trace_index)
            if parent.get(alternative, 0.0) >= confidence:
                diagnostics["corrected_positions"] += 1
                corrected.append(alternative)
            else:
                diagnostics["parent_confidence_abstentions"] += 1
                corrected.append(target)
        denoised.append((events, tuple(corrected)))
    return tuple(denoised), diagnostics


def hierarchical_suffix_denoise_selective(
    examples: Sequence[Trace], *, context_length: int, prior_strength: float = 4.0,
    min_alternative_support: int = 2, min_parent_confidence: float = 0.90,
) -> tuple[tuple[tuple[int, ...], tuple[int, ...]], ...]:
    cleaned, _ = hierarchical_suffix_denoise_selective_with_diagnostics(
        examples, context_length=context_length, prior_strength=prior_strength,
        min_alternative_support=min_alternative_support,
        min_parent_confidence=min_parent_confidence,
    )
    return cleaned

def discover_hierarchical_suffix_selective_edsm(
    examples: Sequence[Trace], *, context_length: int, prior_strength: float = 4.0,
    min_alternative_support: int = 2, min_parent_confidence: float = 0.90,
) -> EDSMMealy | None:
    if not examples:
        return None
    cleaned = hierarchical_suffix_denoise_selective(
        examples, context_length=context_length, prior_strength=prior_strength,
        min_alternative_support=min_alternative_support,
        min_parent_confidence=min_parent_confidence,
    )
    return discover_edsm_mealy(cleaned)
