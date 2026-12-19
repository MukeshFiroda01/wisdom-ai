"""Utility-preserving shared-library benchmark on held-out compositions.

Candidate programs are first fitted to four demonstrations per discovery task.
The remaining two demonstrations are used only to rank/filter exact-fit
candidates by task utility. Shared phrase selection then runs only among
candidates tied for the best validation score. Held-out composition tasks are
never used for candidate selection or library construction.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from collections.abc import Sequence

from research.nra_event.benchmark_shared_mechanism_discovery import (
    _task_examples,
    _task_grid,
)
from research.nra_event.program_candidate_induction import (
    enumerate_matching_programs,
    select_joint_candidates,
    discover_joint_library,
)
from research.nra_event.program_library import learn_library
from research.nra_event.program_induction import synthesize
from research.nra_event.program_library_synthesis import synthesize_with_library


def _validation_score(program: Sequence[str], examples) -> int:
    from research.nra_event.program_induction import execute
    return sum(execute(program, x) == y for x, y in examples)


def _utility_preserving_library(task_examples, *, max_depth: int = 3):
    candidate_sets = []
    validation_scores = []
    examined_total = 0
    started = time.perf_counter()

    for examples in task_examples:
        discovery_examples = examples[:4]
        validation_examples = examples[4:]
        candidates, examined, _ = enumerate_matching_programs(
            discovery_examples, max_depth=max_depth
        )
        if not candidates:
            raise RuntimeError("no exact-fit candidate for discovery examples")
        scored = [(candidate, _validation_score(candidate, validation_examples))
                  for candidate in candidates]
        best_score = max(score for _, score in scored)
        retained = tuple(candidate for candidate, score in scored if score == best_score)
        candidate_sets.append(retained)
        validation_scores.append(best_score / max(1, len(validation_examples)))
        examined_total += examined

    chosen, phrases = select_joint_candidates(
        candidate_sets,
        max_phrase_length=2,
        max_shared_phrases=8,
        min_task_support=3,
    )
    learned = learn_library(
        chosen,
        min_frequency=3,
        max_primitive_length=2,
        max_primitives=8,
    )
    elapsed_ms = (time.perf_counter() - started) * 1000
    return {
        "library": learned.library,
        "chosen_programs": chosen,
        "selected_phrases": phrases,
        "validation_task_accuracy": statistics.mean(validation_scores),
        "validation_best_correct_total": sum(round(v * 2) for v in validation_scores),
        "validation_examples_total": 2 * len(validation_scores),
        "candidate_sets_after_utility_filter": [len(items) for items in candidate_sets],
        "candidate_sets_before_filter": None,
        "candidates_examined": examined_total,
        "selection_wall_ms": elapsed_ms,
    }


def run(*, seeds: Sequence[int] = tuple(range(20261217, 20261247))) -> dict:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be non-empty and unique")
    train_pairs, held_pairs = _task_grid()
    per_seed = []

    for seed in seeds:
        task_examples = []
        for index, (mi, ti) in enumerate(train_pairs):
            hidden = __import__(
                "research.nra_event.benchmark_shared_mechanism_discovery",
                fromlist=["MOTIFS", "TAILS"],
            )
            program = hidden.MOTIFS[mi] + (hidden.TAILS[ti],)
            examples, _ = _task_examples(program, seed + index, train_count=6)
            task_examples.append(examples)

        utility = _utility_preserving_library(task_examples)
        phrase = discover_joint_library(
            task_examples,
            max_depth=3,
            max_phrase_length=2,
            max_shared_phrases=8,
            min_task_support=3,
        )
        utility_library = utility["library"]
        phrase_library = phrase["library"]

        totals = {
            "direct_depth3": {"solved": 0, "exact": 0, "candidates": [], "wall_ms": 0.0},
            "phrase_library": {"solved": 0, "exact": 0, "candidates": [], "wall_ms": 0.0},
            "utility_library": {"solved": 0, "exact": 0, "candidates": [], "wall_ms": 0.0},
        }
        for index, (mi, ti) in enumerate(held_pairs):
            hidden = __import__(
                "research.nra_event.benchmark_shared_mechanism_discovery",
                fromlist=["MOTIFS", "TAILS"],
            )
            program = hidden.MOTIFS[mi] + (hidden.TAILS[ti],)
            examples, heldout = _task_examples(program, seed + 1000 + index, train_count=6)

            started = time.perf_counter()
            direct = synthesize(examples, max_depth=3)
            totals["direct_depth3"]["wall_ms"] += (time.perf_counter() - started) * 1000
            totals["direct_depth3"]["candidates"].append(direct.programs_examined)
            if direct.program is not None:
                totals["direct_depth3"]["solved"] += 1
                totals["direct_depth3"]["exact"] += int(
                    all(direct.apply(x) == y for x, y in heldout)
                )

            for name, library in (
                ("phrase_library", phrase_library),
                ("utility_library", utility_library),
            ):
                started = time.perf_counter()
                result = synthesize_with_library(examples, library, max_depth=2)
                totals[name]["wall_ms"] += (time.perf_counter() - started) * 1000
                totals[name]["candidates"].append(result.programs_examined)
                if result.program is not None:
                    totals[name]["solved"] += 1
                    totals[name]["exact"] += int(
                        all(result.apply(x, library) == y for x, y in heldout)
                    )

        for item in totals.values():
            item["mean_candidates"] = statistics.mean(item.pop("candidates"))
        per_seed.append({
            "seed": seed,
            "training_tasks": len(train_pairs),
            "heldout_tasks": len(held_pairs),
            "utility_validation_task_accuracy": utility["validation_task_accuracy"],
            "utility_validation_best_correct_total": utility["validation_best_correct_total"],
            "utility_validation_examples_total": utility["validation_examples_total"],
            "utility_library_primitive_count": len(utility_library),
            "phrase_library_primitive_count": len(phrase_library),
            "utility_library_definition_tokens": sum(len(v) + 1 for v in utility_library.values()),
            "utility_selection_candidates_examined": utility["candidates_examined"],
            "utility_selection_wall_ms": utility["selection_wall_ms"],
            "utility_candidate_set_sizes_mean": statistics.mean(
                utility["candidate_sets_after_utility_filter"]
            ),
            "methods": totals,
        })

    methods = ("direct_depth3", "phrase_library", "utility_library")
    summary = {}
    for name in methods:
        rows = [seed["methods"][name] for seed in per_seed]
        exact = sum(row["exact"] for row in rows)
        tasks = sum(seed["heldout_tasks"] for seed in per_seed)
        summary[name] = {
            "heldout_exact": exact,
            "heldout_total": tasks,
            "heldout_exact_rate": exact / tasks,
            "mean_candidates_per_task": statistics.mean(row["mean_candidates"] for row in rows),
            "mean_heldout_synthesis_wall_ms_per_seed": statistics.mean(row["wall_ms"] for row in rows),
            "seeds": len(rows),
            "seeds_better_than_direct": sum(
                row["exact"] > direct["exact"]
                for row, direct in zip(rows, [seed["methods"]["direct_depth3"] for seed in per_seed])
            ),
            "seeds_tied_with_direct": sum(
                row["exact"] == direct["exact"]
                for row, direct in zip(rows, [seed["methods"]["direct_depth3"] for seed in per_seed])
            ),
        }
    return {
        "benchmark": "utility_preserving_shared_program_library",
        "seed_count": len(seeds),
        "training_examples_per_discovery_task": 6,
        "discovery_examples_per_task": 4,
        "validation_examples_per_task": 2,
        "training_tasks_per_seed": len(train_pairs),
        "heldout_compositions_per_seed": len(held_pairs),
        "candidate_depth": 3,
        "library_search_depth": 2,
        "selection_rule": "retain candidates with maximum validation exact-match count, then select shared phrases among retained candidates",
        "summary": summary,
        "per_seed": per_seed,
        "scope_warning": "Synthetic known nine-operator DSL only. Validation is limited to two examples per discovery task; held-out compositions are separate and never used in selection.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=list(range(20261217, 20261247)))
    parser.add_argument("--output", default="/tmp/utility-preserving-library.json")
    args = parser.parse_args()
    result = run(seeds=args.seeds)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
        handle.write("\n")
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
