"""Cross-task utility selection for reusable program macros.

A macro is retained only when it increases the number of *other training
 tasks* that can be synthesized at vocabulary depth two. Held-out composition
 tasks are generated separately and never enter macro discovery or selection.
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
from collections.abc import Sequence

from research.nra_event.benchmark_shared_mechanism_discovery import (
    MOTIFS,
    TAILS,
    _task_examples,
    _task_grid,
)
from research.nra_event.program_candidate_induction import enumerate_matching_programs
from research.nra_event.program_induction import synthesize
from research.nra_event.program_library_synthesis import synthesize_with_library

Program = tuple[str, ...]


def _candidate_phrases(task_examples, *, max_depth: int, min_task_support: int):
    support: dict[Program, set[int]] = {}
    examined = 0
    candidate_counts = []
    for task_index, examples in enumerate(task_examples):
        candidates, count, _ = enumerate_matching_programs(examples, max_depth=max_depth)
        examined += count
        candidate_counts.append(len(candidates))
        for candidate in candidates:
            for start in range(len(candidate) - 1):
                phrase = tuple(candidate[start : start + 2])
                support.setdefault(phrase, set()).add(task_index)
    phrases = tuple(sorted(
        phrase for phrase, tasks in support.items()
        if len(tasks) >= min_task_support
    ))
    return phrases, examined, candidate_counts, {
        "candidate_phrase_count": len(phrases),
        "phrase_support": {"/".join(p): len(support[p]) for p in phrases},
    }


def _training_utility(task_examples, library: dict[str, Program]) -> dict:
    solved = 0
    candidates = 0
    wall_started = time.perf_counter()
    cpu_started = time.process_time()
    for examples in task_examples:
        result = synthesize_with_library(examples, library, max_depth=2)
        candidates += result.programs_examined
        solved += int(result.program is not None)
    return {
        "solved": solved, "total": len(task_examples),
        "candidates_examined": candidates,
        "wall_ms": (time.perf_counter() - wall_started) * 1000,
        "cpu_ms": (time.process_time() - cpu_started) * 1000,
    }


def _select_by_cross_task_utility(
    task_examples,
    *,
    max_depth: int = 3,
    min_task_support: int = 3,
    max_primitives: int = 8,
):
    discovery_wall_started = time.perf_counter()
    discovery_cpu_started = time.process_time()
    phrases, discovery_examined, candidate_counts, phrase_report = _candidate_phrases(
        task_examples, max_depth=max_depth, min_task_support=min_task_support
    )
    discovery_wall_ms = (time.perf_counter() - discovery_wall_started) * 1000
    discovery_cpu_ms = (time.process_time() - discovery_cpu_started) * 1000
    selected: list[Program] = []
    baseline = _training_utility(task_examples, {})
    current = baseline
    trace = []
    selection_candidate_evaluations = baseline["candidates_examined"]
    selection_utility_wall_ms = baseline["wall_ms"]
    selection_utility_cpu_ms = baseline["cpu_ms"]

    # Greedy forward selection. Each proposed macro must improve the number of
    # distinct training tasks solved at depth two; ties are rejected.
    remaining = list(phrases)
    started = time.perf_counter()
    while remaining and len(selected) < max_primitives:
        best_phrase = None
        best_result = None
        for phrase in remaining:
            trial = selected + [phrase]
            library = {f"macro_{i}": body for i, body in enumerate(trial)}
            result = _training_utility(task_examples, library)
            selection_candidate_evaluations += result["candidates_examined"]
            selection_utility_wall_ms += result["wall_ms"]
            selection_utility_cpu_ms += result["cpu_ms"]
            if (
                best_result is None
                or result["solved"] > best_result["solved"]
                or (
                    result["solved"] == best_result["solved"]
                    and result["candidates_examined"] < best_result["candidates_examined"]
                )
            ):
                best_phrase, best_result = phrase, result
        if best_phrase is None or best_result["solved"] <= current["solved"]:
            break
        selected.append(best_phrase)
        remaining.remove(best_phrase)
        trace.append({
            "selected_phrase": list(best_phrase),
            "training_tasks_solved": best_result["solved"],
            "candidate_evaluations": best_result["candidates_examined"],
        })
        current = best_result

    elapsed_ms = (time.perf_counter() - started) * 1000
    library = {f"macro_{i}": body for i, body in enumerate(selected)}
    return {
        "library": library,
        "selected_phrases": selected,
        "candidate_phrases": phrases,
        "baseline_training_utility": baseline,
        "final_training_utility": current,
        "selection_trace": trace,
        "selection_wall_ms": elapsed_ms + baseline["wall_ms"],
        "discovery_wall_ms": discovery_wall_ms,
        "discovery_cpu_ms": discovery_cpu_ms,
        "selection_utility_wall_ms": selection_utility_wall_ms,
        "selection_utility_cpu_ms": selection_utility_cpu_ms,
        "selection_candidate_evaluations": selection_candidate_evaluations,
        "library_json_bytes": len(json.dumps(library, sort_keys=True).encode("utf-8")),
        "candidate_programs_examined": discovery_examined,
        "candidate_counts_per_task": candidate_counts,
        **phrase_report,
    }


def run(
    *,
    seeds: Sequence[int] = tuple(range(20261247, 20261277)),
    max_primitives: int = 8,
    timing_repetitions: int = 7,
) -> dict:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be non-empty and unique")
    if timing_repetitions < 3:
        raise ValueError("timing_repetitions must be at least 3")
    train_pairs, held_pairs = _task_grid()
    per_seed = []

    for seed in seeds:
        task_examples = []
        for index, (mi, ti) in enumerate(train_pairs):
            program = MOTIFS[mi] + (TAILS[ti],)
            examples, _ = _task_examples(program, seed + index, train_count=6)
            task_examples.append(examples)

        utility = _select_by_cross_task_utility(
            task_examples, max_depth=3, min_task_support=3,
            max_primitives=max_primitives,
        )
        library = utility["library"]
        methods = {
            name: {"solved": 0, "exact": 0, "candidates": 0, "wall_ms": 0.0, "cpu_ms": 0.0}
            for name in ("direct_depth3", "direct_depth2", "cross_task_utility")
        }
        for index, (mi, ti) in enumerate(held_pairs):
            program = MOTIFS[mi] + (TAILS[ti],)
            examples, heldout = _task_examples(program, seed + 1000 + index, train_count=6)
            # Correctness/candidate counts are collected once. Timing is measured
            # separately after one warm-up, with rotated method order and repeated
            # samples to reduce first-call and fixed-order bias.
            direct3 = synthesize(examples, max_depth=3)
            direct2 = synthesize(examples, max_depth=2)
            macro = synthesize_with_library(examples, library, max_depth=2)
            timing_functions = {
                "direct_depth3": lambda: synthesize(examples, max_depth=3),
                "direct_depth2": lambda: synthesize(examples, max_depth=2),
                "cross_task_utility": lambda: synthesize_with_library(examples, library, max_depth=2),
            }
            for fn in timing_functions.values():
                fn()  # warm-up; excluded from measurements
            wall_samples = {name: [] for name in timing_functions}
            cpu_samples = {name: [] for name in timing_functions}
            timing_names = list(timing_functions)
            rotation = (seed + index) % len(timing_names)
            timing_names = timing_names[rotation:] + timing_names[:rotation]
            for repetition in range(timing_repetitions):
                order = timing_names[repetition % len(timing_names):] + timing_names[:repetition % len(timing_names)]
                for name in order:
                    fn = timing_functions[name]
                    started = time.perf_counter(); cpu = time.process_time()
                    fn()
                    wall_samples[name].append((time.perf_counter() - started) * 1000)
                    cpu_samples[name].append((time.process_time() - cpu) * 1000)
            measured = {
                name: (statistics.median(wall_samples[name]), statistics.median(cpu_samples[name]))
                for name in timing_functions
            }
            direct3_wall, direct3_cpu = measured["direct_depth3"]
            direct2_wall, direct2_cpu = measured["direct_depth2"]
            macro_wall, macro_cpu = measured["cross_task_utility"]
            for name, result in (
                ("direct_depth3", direct3),
                ("direct_depth2", direct2),
                ("cross_task_utility", macro),
            ):
                methods[name]["solved"] += int(result.program is not None)
                methods[name]["exact"] += int(
                    result.program is not None and all(
                        (result.apply(x) if name != "cross_task_utility"
                         else result.apply(x, library)) == y
                        for x, y in heldout
                    )
                )
                methods[name]["candidates"] += result.programs_examined
            methods["direct_depth3"]["wall_ms"] += direct3_wall
            methods["direct_depth3"]["cpu_ms"] += direct3_cpu
            methods["direct_depth2"]["wall_ms"] += direct2_wall
            methods["direct_depth2"]["cpu_ms"] += direct2_cpu
            methods["cross_task_utility"]["wall_ms"] += macro_wall
            methods["cross_task_utility"]["cpu_ms"] += macro_cpu

        per_seed.append({
            "seed": seed,
            "training_tasks": len(train_pairs),
            "heldout_compositions": len(held_pairs),
            "training_depth2_solved_before": utility["baseline_training_utility"]["solved"],
            "training_depth2_solved_after": utility["final_training_utility"]["solved"],
            "selected_phrases": [list(p) for p in utility["selected_phrases"]],
            "phrase_pool_size": utility["candidate_phrase_count"],
            "selection_wall_ms": utility["selection_wall_ms"],
            "discovery_wall_ms": utility["discovery_wall_ms"],
            "discovery_cpu_ms": utility["discovery_cpu_ms"],
            "selection_utility_wall_ms": utility["selection_utility_wall_ms"],
            "selection_utility_cpu_ms": utility["selection_utility_cpu_ms"],
            "selection_candidate_evaluations": utility["selection_candidate_evaluations"],
            "library_json_bytes": utility["library_json_bytes"],
            "candidate_programs_examined": utility["candidate_programs_examined"],
            "selection_trace": utility["selection_trace"],
            "methods": methods,
        })

    summary = {}
    for name in ("direct_depth3", "direct_depth2", "cross_task_utility"):
        rows = [seed["methods"][name] for seed in per_seed]
        total = sum(seed["heldout_compositions"] for seed in per_seed)
        summary[name] = {
            "heldout_exact": sum(row["exact"] for row in rows),
            "heldout_total": total,
            "heldout_exact_rate": sum(row["exact"] for row in rows) / total,
            "heldout_solved": sum(row["solved"] for row in rows),
            "mean_candidate_evaluations_per_task": statistics.mean(
                row["candidates"] / len(held_pairs) for row in rows
            ),
            "mean_wall_ms_per_task": statistics.mean(
                row["wall_ms"] / len(held_pairs) for row in rows
            ),
            "mean_cpu_ms_per_task": statistics.mean(
                row["cpu_ms"] / len(held_pairs) for row in rows
            ),
        }
    return {
        "benchmark": "cross_task_utility_program_library",
        "seed_count": len(seeds),
        "training_tasks_per_seed": len(train_pairs),
        "heldout_compositions_per_seed": len(held_pairs),
        "train_examples_per_task": 6,
        "candidate_program_depth": 3,
        "library_search_depth": 2,
        "max_primitives": max_primitives,
        "timing_repetitions": timing_repetitions,
        "timing_method": "one warm-up per method; median of repeated wall/CPU timings per task; method order rotated by seed and repetition",
        "selection_objective": (
            "greedily add a shared two-operator macro only when it increases "
            "the number of distinct training tasks exactly synthesizable at "
            "vocabulary depth two; held-out compositions are never consulted"
        ),
        "summary": summary,
        "mean_training_depth2_solved_before": statistics.mean(
            row["training_depth2_solved_before"] for row in per_seed
        ),
        "mean_training_depth2_solved_after": statistics.mean(
            row["training_depth2_solved_after"] for row in per_seed
        ),
        "mean_selected_primitives": statistics.mean(
            len(row["selected_phrases"]) for row in per_seed
        ),
        "mean_selection_wall_ms": statistics.mean(
            row["selection_wall_ms"] for row in per_seed
        ),
        "mean_discovery_wall_ms": statistics.mean(
            row["discovery_wall_ms"] for row in per_seed
        ),
        "mean_selection_candidate_evaluations": statistics.mean(
            row["selection_candidate_evaluations"] for row in per_seed
        ),
        "mean_library_json_bytes": statistics.mean(
            row["library_json_bytes"] for row in per_seed
        ),
        "mean_library_build_wall_ms": statistics.mean(
            row["discovery_wall_ms"] + row["selection_wall_ms"] for row in per_seed
        ),
        "per_seed": per_seed,
        "scope_warning": (
            "Synthetic known nine-operator DSL only. Training utility is "
            "measured on the 12 discovery tasks; the six held-out motif/tail "
            "compositions per seed are untouched until final evaluation. "
            "This is not cross-domain transfer or open-ended primitive invention."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+",
                        default=list(range(20261247, 20261277)))
    parser.add_argument("--max-primitives", type=int, default=8)
    parser.add_argument("--output", default="/tmp/cross-task-utility-library.json")
    args = parser.parse_args()
    result = run(seeds=args.seeds, max_primitives=args.max_primitives)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
        handle.write("\n")
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
