"""Multi-task candidate induction for discovering shared program structure.

Unlike single-solution synthesis, this module retains every program up to a
bounded depth that exactly fits one task's demonstrations. It then selects
candidate programs jointly using cross-task phrase support before learning a
reusable library. All selection uses training I/O examples only.
"""
from __future__ import annotations

from collections import defaultdict
from itertools import product
from time import perf_counter
from typing import Sequence

from research.nra_event.program_induction import OPERATORS, execute
from research.nra_event.program_library import Library, learn_library

Program = tuple[str, ...]
Examples = Sequence[tuple[Sequence[int], Sequence[int]]]


def enumerate_matching_programs(
    examples: Examples,
    *,
    max_depth: int = 3,
) -> tuple[tuple[Program, ...], int, float]:
    """Return all programs up to max_depth that exactly fit the examples."""
    if not examples:
        raise ValueError("at least one example is required")
    if max_depth < 0:
        raise ValueError("max_depth must be non-negative")
    normalized = tuple((tuple(x), tuple(y)) for x, y in examples)
    names = tuple(OPERATORS)
    matches: list[Program] = []
    examined = 0
    started = perf_counter()

    if all(x == y for x, y in normalized):
        matches.append(())
    for depth in range(1, max_depth + 1):
        for candidate in product(names, repeat=depth):
            examined += 1
            if all(execute(candidate, x) == y for x, y in normalized):
                matches.append(candidate)

    return tuple(matches), examined, (perf_counter() - started) * 1000


def _phrases(program: Program, max_length: int) -> set[Program]:
    found: set[Program] = set()
    for start in range(len(program)):
        for size in range(2, min(max_length, len(program) - start) + 1):
            found.add(program[start : start + size])
    return found


def select_joint_candidates(
    candidate_sets: Sequence[Sequence[Program]],
    *,
    max_phrase_length: int = 3,
    max_shared_phrases: int = 8,
    min_task_support: int = 3,
) -> tuple[tuple[Program, ...], tuple[Program, ...]]:
    """Select one exact-fit candidate per task to maximize shared phrases.

    Phrase support is counted once per task, regardless of how many candidate
    programs contain it. The selection is deterministic and uses no held-out
    examples or hidden task labels.
    """
    if not candidate_sets or any(not candidates for candidates in candidate_sets):
        raise ValueError("every task must have at least one exact-fit candidate")
    if max_phrase_length < 2 or max_shared_phrases < 0 or min_task_support < 2:
        raise ValueError("invalid phrase-selection configuration")

    support: dict[Program, set[int]] = defaultdict(set)
    for task_index, candidates in enumerate(candidate_sets):
        task_phrases: set[Program] = set()
        for candidate in candidates:
            task_phrases.update(_phrases(tuple(candidate), max_phrase_length))
        for phrase in task_phrases:
            support[phrase].add(task_index)

    ranked = []
    for phrase, tasks in support.items():
        if len(tasks) < min_task_support:
            continue
        estimated_savings = len(tasks) * (len(phrase) - 1) - len(phrase)
        if estimated_savings > 0:
            ranked.append((estimated_savings, len(tasks), len(phrase), phrase))
    ranked.sort(key=lambda row: (-row[0], -row[1], -row[2], row[3]))
    selected_phrases = tuple(row[3] for row in ranked[:max_shared_phrases])

    chosen: list[Program] = []
    for candidates in candidate_sets:
        normalized = [tuple(candidate) for candidate in candidates]
        best = min(
            normalized,
            key=lambda candidate: (
                -sum(
                    any(
                        candidate[start : start + len(phrase)] == phrase
                        for start in range(len(candidate) - len(phrase) + 1)
                    )
                    for phrase in selected_phrases
                ),
                len(candidate),
                candidate,
            ),
        )
        chosen.append(best)

    return tuple(chosen), selected_phrases


def select_candidates_by_global_compression_cost(
    candidate_sets: Sequence[Sequence[Program]],
    *,
    max_phrase_length: int = 3,
    min_task_support: int = 3,
    max_sweeps: int = 6,
    allow_nested_primitives: bool = True,
) -> tuple[tuple[Program, ...], tuple[Program, ...], int]:
    """Coordinate-descent selection minimizing corpus description length.

    Each candidate must already be an exact fit for its task. For each task,
    try its candidate programs against the current choices for all other tasks.
    The objective is encoded program tokens plus primitive bodies and one
    declaration token per primitive. This is a deterministic heuristic, not
    a globally optimal solver.
    """
    if not candidate_sets or any(not candidates for candidates in candidate_sets):
        raise ValueError("every task must have at least one exact-fit candidate")
    if max_phrase_length < 2 or min_task_support < 2 or max_sweeps < 1:
        raise ValueError("invalid global-selection configuration")

    chosen = [
        min((tuple(candidate) for candidate in candidates), key=lambda p: (len(p), p))
        for candidates in candidate_sets
    ]
    evaluations = 0

    def objective(programs: Sequence[Program]) -> tuple[int, tuple[Program, ...], Library]:
        learned = learn_library(
            programs,
            min_frequency=min_task_support,
            max_primitive_length=max_phrase_length,
            max_primitives=8,
            allow_nested_primitives=allow_nested_primitives,
        )
        declaration_and_body_cost = sum(len(body) + 1 for body in learned.library.values())
        encoded_cost = sum(len(program) for program in learned.compressed_programs)
        return encoded_cost + declaration_and_body_cost, tuple(learned.library.values()), learned.library

    best_cost, _, best_library = objective(chosen)
    for _ in range(max_sweeps):
        changed = False
        for task_index, candidates in enumerate(candidate_sets):
            local_best = chosen[task_index]
            local_cost = best_cost
            for candidate in sorted({tuple(item) for item in candidates}, key=lambda p: (len(p), p)):
                trial = list(chosen)
                trial[task_index] = candidate
                cost, _, _ = objective(trial)
                evaluations += 1
                if cost < local_cost or (cost == local_cost and candidate < local_best):
                    local_cost = cost
                    local_best = candidate
            if local_best != chosen[task_index]:
                chosen[task_index] = local_best
                best_cost, _, best_library = objective(chosen)
                changed = True
        if not changed:
            break

    final_cost, _, best_library = objective(chosen)
    selected_phrases = tuple(tuple(body) for body in best_library.values())
    return tuple(chosen), selected_phrases, evaluations


def discover_joint_library(
    task_examples: Sequence[Examples],
    *,
    max_depth: int = 3,
    max_phrase_length: int = 3,
    max_shared_phrases: int = 8,
    min_task_support: int = 3,
    allow_nested_primitives: bool = True,
    candidate_selector: str = "phrase_support",
    selector_max_sweeps: int = 6,
) -> dict:
    """Enumerate exact-fit candidates and learn a shared library.

    phrase_support is the original selector. global_compression_cost is a
    predeclared ablation that selects candidates by coordinate descent on the
    complete corpus description length. Both selectors use training examples
    only; the alternative is diagnostic, not presumed better.
    """
    candidate_sets = []
    examined_total = 0
    elapsed_total_ms = 0.0
    for examples in task_examples:
        candidates, examined, elapsed_ms = enumerate_matching_programs(
            examples, max_depth=max_depth
        )
        if not candidates:
            raise RuntimeError("no exact-fit program found within the depth bound")
        candidate_sets.append(candidates)
        examined_total += examined
        elapsed_total_ms += elapsed_ms

    selector_evaluations = 0
    if candidate_selector == "phrase_support":
        chosen, selected_phrases = select_joint_candidates(
            candidate_sets,
            max_phrase_length=max_phrase_length,
            max_shared_phrases=max_shared_phrases,
            min_task_support=min_task_support,
        )
    elif candidate_selector == "global_compression_cost":
        chosen, selected_phrases, selector_evaluations = (
            select_candidates_by_global_compression_cost(
                candidate_sets,
                max_phrase_length=max_phrase_length,
                min_task_support=min_task_support,
                max_sweeps=selector_max_sweeps,
                allow_nested_primitives=allow_nested_primitives,
            )
        )
    else:
        raise ValueError(
            "candidate_selector must be 'phrase_support' or 'global_compression_cost'"
        )
    learned = learn_library(
        chosen,
        min_frequency=min_task_support,
        max_primitive_length=max_phrase_length,
        max_primitives=max_shared_phrases,
        allow_nested_primitives=allow_nested_primitives,
    )
    return {
        "chosen_programs": chosen,
        "candidate_sets": tuple(candidate_sets),
        "selected_phrases": selected_phrases,
        "candidate_selector": candidate_selector,
        "selector_evaluations": selector_evaluations,
        "library": learned.library,
        "candidate_counts_per_task": [len(candidates) for candidates in candidate_sets],
        "candidates_examined_total": examined_total,
        "enumeration_elapsed_ms": elapsed_total_ms,
        "library_definition_tokens": sum(
            len(body) + 1 for body in learned.library.values()
        ),
    }
