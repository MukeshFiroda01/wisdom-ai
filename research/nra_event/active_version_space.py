"""Active version-space synthesis for the NRA toy DSL.

Unlike first-fit CEGIS, this keeps every program consistent with observations
and chooses oracle queries that maximally partition the remaining hypotheses.
The oracle is a finite experimental interface, not a formal proof oracle.
"""
from __future__ import annotations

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
) -> tuple[list[Program], int, int, int]:
    """Enumerate the same bounded grammar while reusing each prefix's states.

    Prefixes are never pruned for failing to match the target: later operators
    may transform a nonmatching intermediate state into a matching program.
    Returns candidates, complete programs examined, legacy candidate-example
    checks (with the same early-mismatch convention), and operator applications.
    """
    if max_depth < 0:
        raise ValueError("max_depth must be non-negative")
    names = tuple(library)
    candidates_by_depth: list[list[Program]] = [[] for _ in range(max_depth + 1)]
    examined = 0
    candidate_checks = 0
    operator_applications = 0
    if all(x == y for x, y in examples):
        candidates_by_depth[0].append(())

    # Each recursion frame owns the states for its prefix. Memory is bounded by
    # O(max_depth * number_of_examples * state_size), not the whole search tree.
    def visit(prefix: Program, states: tuple[tuple[int, ...], ...]) -> None:
        nonlocal examined, candidate_checks, operator_applications
        if len(prefix) >= max_depth:
            return
        for name in names:
            next_prefix = prefix + (name,)
            next_states = tuple(tuple(library[name](state)) for state in states)
            operator_applications += len(states)
            examined += 1
            matches = True
            for actual, (_, expected) in zip(next_states, examples):
                candidate_checks += 1
                if actual != expected:
                    matches = False
                    break
            if matches:
                candidates_by_depth[len(next_prefix)].append(next_prefix)
            visit(next_prefix, next_states)

    visit((), tuple(x for x, _ in examples))
    candidates = [program for level in candidates_by_depth for program in level]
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
