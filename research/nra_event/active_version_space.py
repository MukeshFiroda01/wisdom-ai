"""Active version-space synthesis for the NRA toy DSL.

Unlike first-fit CEGIS, this keeps every program consistent with observations
and chooses oracle queries that maximally partition the remaining hypotheses.
The oracle is a finite experimental interface, not a formal proof oracle.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from itertools import product
from time import perf_counter
from typing import Callable, Literal, Mapping, Sequence

from research.nra_event.program_induction import OPERATORS

Example = tuple[Sequence[int], Sequence[int]]
Oracle = Callable[[Sequence[int]], Sequence[int]]
Program = tuple[str, ...]


@dataclass(frozen=True)
class ActiveVersionSpaceResult:
    program: Program | None
    initial_candidates: int
    remaining_candidates: int
    oracle_queries: int
    queried_inputs: tuple[tuple[int, ...], ...]
    candidate_history: tuple[int, ...]
    resolved_on_query_pool: bool
    programs_examined: int
    elapsed_ms: float
    signature_evaluations: int = 0
    program_evaluations: int = 0


def _execute(program: Program, values: Sequence[int], library: Mapping[str, Callable]) -> tuple[int, ...]:
    state = tuple(values)
    for name in program:
        state = tuple(library[name](state))
    return state


def _enumerate_version_space(
    examples: Sequence[tuple[tuple[int, ...], tuple[int, ...]]],
    max_depth: int,
    library: Mapping[str, Callable],
) -> tuple[list[Program], int, int]:
    names = tuple(library)
    candidates: list[Program] = []
    examined = 0
    evaluations = 0
    if all(x == y for x, y in examples):
        candidates.append(())
    for depth in range(1, max_depth + 1):
        for candidate in product(names, repeat=depth):
            examined += 1
            matches = True
            for x, y in examples:
                evaluations += 1
                if _execute(candidate, x, library) != y:
                    matches = False
                    break
            if matches:
                candidates.append(candidate)
    return candidates, examined, evaluations



def _enumerate_version_space_prefix_shared(
    examples: Sequence[tuple[tuple[int, ...], tuple[int, ...]]],
    max_depth: int,
    library: Mapping[str, Callable],
    *,
    max_cache_entries: int | None = None,
) -> tuple[list[Program], int, int, int]:
    """Enumerate the same grammar with lazy per-example prefix-state reuse.

    Prefixes are encoded as mixed-radix integer IDs. This avoids allocating a
    tuple key for every cached prefix/example pair while preserving lazy state
    evaluation and the reference algorithm's candidate order. State values
    remain ordinary Python tuples, so arbitrary-size integers are supported.
    """
    if max_depth < 0:
        raise ValueError("max_depth must be non-negative")
    if max_cache_entries is not None and max_cache_entries < 0:
        raise ValueError("max_cache_entries must be non-negative or None")
    names = tuple(library)
    name_ids = {name: index for index, name in enumerate(names)}
    example_count = len(examples)
    base = len(names)
    depth_offsets = [0]
    level_size = 1
    for _ in range(max_depth):
        depth_offsets.append(depth_offsets[-1] + level_size * example_count)
        level_size *= base

    candidates: list[Program] = []
    examined = 0
    candidate_checks = 0
    operator_applications = 0
    # Shallow searches avoid integer encoding overhead; at depth five and
    # beyond, integer keys reduce the much larger tuple-key allocation cost.
    cache_mode = "integer" if max_depth >= 5 else "tuple"
    cache: OrderedDict[object, tuple[int, ...]] = OrderedDict()

    def remember(key: object, state: tuple[int, ...]) -> None:
        if max_cache_entries == 0:
            return
        cache[key] = state
        cache.move_to_end(key)
        if max_cache_entries is not None and len(cache) > max_cache_entries:
            cache.popitem(last=False)

    def state_for_code(code: int, depth: int, example_index: int) -> tuple[int, ...]:
        nonlocal operator_applications
        key = depth_offsets[depth] + code * example_count + example_index
        if key in cache:
            cache.move_to_end(key)
            return cache[key]
        if depth == 0:
            state = tuple(examples[example_index][0])
        else:
            parent_code, operator_id = divmod(code, base)
            operator_name = names[operator_id]
            state = tuple(
                library[operator_name](state_for_code(parent_code, depth - 1, example_index))
            )
            operator_applications += 1
        remember(key, state)
        return state

    def state_for(prefix: Program, example_index: int) -> tuple[int, ...]:
        if cache_mode == "tuple":
            nonlocal operator_applications
            key = (prefix, example_index)
            if key in cache:
                cache.move_to_end(key)
                return cache[key]
            if not prefix:
                state = tuple(examples[example_index][0])
            else:
                state = tuple(
                    library[prefix[-1]](state_for(prefix[:-1], example_index))
                )
                operator_applications += 1
            remember(key, state)
            return state
        code = 0
        for name in prefix:
            code = code * base + name_ids[name]
        return state_for_code(code, len(prefix), example_index)

    if all(x == y for x, y in examples):
        candidates.append(())
    for depth in range(1, max_depth + 1):
        for candidate in product(names, repeat=depth):
            examined += 1
            matches = True
            for example_index, (_, expected) in enumerate(examples):
                candidate_checks += 1
                if state_for(candidate, example_index) != expected:
                    matches = False
                    break
            if matches:
                candidates.append(candidate)
    return candidates, examined, candidate_checks, operator_applications


def _description_length(program: Program, library: Mapping[str, Callable] | None = None) -> int:
    """Finite grammar code length: Elias-gamma depth plus fixed-width operator IDs."""
    depth = len(program)
    depth_code_bits = 2 * ((depth + 1).bit_length() - 1) + 1
    operator_count = len(OPERATORS if library is None else library)
    operator_bits = max(1, (operator_count - 1).bit_length())
    return depth_code_bits + depth * operator_bits


def _partition_score(candidates: Sequence[Program], x: tuple[int, ...], library: Mapping[str, Callable]) -> int:
    """Sum of squared bucket sizes; lower means a more balanced split."""
    counts: dict[tuple[int, ...], int] = {}
    for program in candidates:
        output = _execute(program, x, library)
        counts[output] = counts.get(output, 0) + 1
    return sum(size * size for size in counts.values())


def synthesize_by_version_space_queries(
    examples: Sequence[Example],
    query_inputs: Sequence[Sequence[int]],
    oracle: Oracle,
    *,
    max_depth: int = 3,
    max_queries: int = 32,
    strategy: Literal["active", "fixed", "behavior_uniform", "mdl_behavior"] = "active",
    signature_inputs: Sequence[Sequence[int]] | None = None,
    operator_library: Mapping[str, Callable] | None = None,
) -> ActiveVersionSpaceResult:
    """Filter exact-fit programs using active, fixed, or behavior-normalized queries. MDL uses a declared finite-grammar code length.

    A successful result means only that the chosen program is behaviorally
    indistinguishable from remaining candidates on the supplied finite query
    pool. It is not a proof of correctness outside that pool.
    """
    if not examples:
        raise ValueError("at least one example is required")
    if not query_inputs:
        raise ValueError("at least one query input is required")
    if max_depth < 0 or max_queries < 0:
        raise ValueError("max_depth and max_queries must be non-negative")
    if strategy not in ("active", "fixed", "behavior_uniform", "mdl_behavior"):
        raise ValueError("strategy must be active, fixed, behavior_uniform, or mdl_behavior")
    if strategy in ("behavior_uniform", "mdl_behavior") and not signature_inputs:
        raise ValueError("signature_inputs must be a non-empty independent probe set")

    normalized = tuple((tuple(x), tuple(y)) for x, y in examples)
    known = {x for x, _ in normalized}
    pool = tuple(dict.fromkeys(tuple(x) for x in query_inputs if tuple(x) not in known))
    if not pool:
        raise ValueError("query pool must contain an input not present in examples")

    library = dict(OPERATORS if operator_library is None else operator_library)
    if not library:
        raise ValueError("operator_library must contain at least one operator")
    started = perf_counter()
    candidates, examined, program_evaluations = _enumerate_version_space(normalized, max_depth, library)
    initial_count = len(candidates)
    queried: list[tuple[int, ...]] = []
    history = [len(candidates)]
    remaining = list(pool)
    signature_evaluations = 0
    probes = tuple(tuple(x) for x in (signature_inputs or ()))
    if strategy in ("behavior_uniform", "mdl_behavior"):
        probe_set = set(probes)
        if len(probe_set) != len(probes):
            raise ValueError("signature_inputs must not contain duplicates")
        if probe_set.intersection(known) or probe_set.intersection(pool):
            raise ValueError("signature_inputs must be disjoint from training and query inputs")
    signatures: dict[tuple[tuple[int, ...], ...], list[Program]] = {}
    class_weights: dict[tuple[tuple[int, ...], ...], float] = {}
    if strategy in ("behavior_uniform", "mdl_behavior"):
        for program in candidates:
            signature = tuple(_execute(program, x, library) for x in probes)
            signature_evaluations += len(probes)
            program_evaluations += len(probes)
            signatures.setdefault(signature, []).append(program)
        for signature, programs in signatures.items():
            class_weights[signature] = (
                1.0 if strategy == "behavior_uniform"
                else sum(2.0 ** (-_description_length(p, library)) for p in programs)
            )

    while candidates and remaining and len(queried) < max_queries:
        discriminating = []
        outputs_by_input: dict[tuple[int, ...], list[tuple[int, ...]]] = {}
        for x in remaining:
            outputs = [_execute(program, x, library) for program in candidates]
            program_evaluations += len(candidates)
            outputs_by_input[x] = outputs
            if len(set(outputs)) > 1:
                discriminating.append(x)
        if not discriminating:
            break
        if strategy in ("active", "fixed"):
            if strategy == "active":
                def partition_score_from_outputs(x: tuple[int, ...]) -> int:
                    counts: dict[tuple[int, ...], int] = {}
                    for output in outputs_by_input[x]:
                        counts[output] = counts.get(output, 0) + 1
                    return sum(size * size for size in counts.values())

                selected = min(
                    discriminating,
                    key=lambda x: (partition_score_from_outputs(x), remaining.index(x)),
                )
            else:
                selected = discriminating[0]
        else:
            def weighted_score(x: tuple[int, ...]) -> float:
                buckets: dict[tuple[int, ...], float] = {}
                output_by_program = dict(zip(candidates, outputs_by_input[x]))
                for signature, members in signatures.items():
                    raw = [2.0 ** (-_description_length(p, library)) if strategy == "mdl_behavior" else 1.0
                           for p in members]
                    total = sum(raw)
                    for program, prior in zip(members, raw):
                        output = output_by_program[program]
                        mass = class_weights[signature] * prior / total
                        buckets[output] = buckets.get(output, 0.0) + mass
                return sum(weight * weight for weight in buckets.values())

            selected = min(discriminating, key=lambda x: (weighted_score(x), remaining.index(x)))

        expected = tuple(oracle(selected))
        queried.append(selected)
        remaining.remove(selected)
        filtered = []
        for program in candidates:
            program_evaluations += 1
            if _execute(program, selected, library) == expected:
                filtered.append(program)
        candidates = filtered
        history.append(len(candidates))
        if strategy in ("behavior_uniform", "mdl_behavior"):
            surviving: dict[tuple[tuple[int, ...], ...], list[Program]] = {}
            for program in candidates:
                signature = tuple(_execute(program, probe, library) for probe in probes)
                signature_evaluations += len(probes)
                program_evaluations += len(probes)
                surviving.setdefault(signature, []).append(program)
            signatures = surviving
            class_weights = {
                signature: (
                    1.0 if strategy == "behavior_uniform"
                    else sum(2.0 ** (-_description_length(program, library)) for program in members)
                )
                for signature, members in signatures.items()
            }

    resolved = bool(candidates)
    if candidates:
        for x in pool:
            outputs = [_execute(program, x, library) for program in candidates]
            program_evaluations += len(candidates)
            if len(set(outputs)) > 1:
                resolved = False
                break
    chosen = min(candidates, key=lambda p: (len(p), p)) if candidates else None
    return ActiveVersionSpaceResult(
        program=chosen,
        initial_candidates=initial_count,
        remaining_candidates=len(candidates),
        oracle_queries=len(queried),
        queried_inputs=tuple(queried),
        candidate_history=tuple(history),
        resolved_on_query_pool=resolved,
        programs_examined=examined,
        elapsed_ms=(perf_counter() - started) * 1000,
        signature_evaluations=signature_evaluations,
        program_evaluations=program_evaluations,
    )
