"""Confirmatory-scale G2 audit of cross-task-utility primitive selection.

The utility selector is trained only on the 102 training programs. It is
evaluated on the 204 distinct held-out three-operator programs used by the
frozen G2 composition benchmark. The conventional BFS comparator receives the
same per-held-out-task demonstrations. Setup, selection, serialization and
reuse timing are reported separately; this is an exploratory method audit and
does not alter the frozen G2 primary result.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import time
from pathlib import Path
from typing import Sequence

import numpy as np

from research.nra_event.benchmark_cross_task_utility_library import (
    _select_by_cross_task_utility,
)
from research.nra_event.benchmark_g2_unseen_compositions import (
    HELDOUT_PROGRAMS,
    TRAIN_PROGRAMS,
    _examples,
)
from research.nra_event.program_induction import synthesize
from research.nra_event.program_library_synthesis import synthesize_with_library

DEFAULT_SEEDS = tuple(range(20280101, 20280131))
BOOTSTRAP_REPLICATES = 10_000




def _heldout_motif_coverage(programs, candidate_phrases, selected_phrases):
    """Post-selection motif audit; held-out programs never affect selection."""
    candidate = {tuple(p) for p in candidate_phrases}
    selected = {tuple(p) for p in selected_phrases}
    rows = []
    occurrence_total = candidate_occurrences = selected_occurrences = 0
    unique_total = candidate_unique = selected_unique = 0
    for program in programs:
        true_phrases = [tuple(program[i:i + 2]) for i in range(len(program) - 1)]
        unique_phrases = set(true_phrases)
        candidate_hits = [p for p in true_phrases if p in candidate]
        selected_hits = [p for p in true_phrases if p in selected]
        candidate_unique_hits = unique_phrases & candidate
        selected_unique_hits = unique_phrases & selected
        occurrence_total += len(true_phrases)
        candidate_occurrences += len(candidate_hits)
        selected_occurrences += len(selected_hits)
        unique_total += len(unique_phrases)
        candidate_unique += len(candidate_unique_hits)
        selected_unique += len(selected_unique_hits)
        rows.append({
            "program": list(program),
            "true_adjacent_phrases": [list(p) for p in true_phrases],
            "candidate_pool_hits": [list(p) for p in candidate_hits],
            "selected_library_hits": [list(p) for p in selected_hits],
            "identifiable": bool(candidate_hits),
            "selected": bool(selected_hits),
            "candidate_unique_motif_fraction": len(candidate_unique_hits) / len(unique_phrases) if unique_phrases else 0.0,
            "selected_unique_motif_fraction": len(selected_unique_hits) / len(unique_phrases) if unique_phrases else 0.0,
        })
    n = len(rows)
    return {
        "heldout_programs": n,
        "programs_with_candidate_pool_hit": sum(r["identifiable"] for r in rows),
        "candidate_pool_coverage_rate": sum(r["identifiable"] for r in rows) / n if n else 0.0,
        "programs_with_selected_library_hit": sum(r["selected"] for r in rows),
        "selected_library_coverage_rate": sum(r["selected"] for r in rows) / n if n else 0.0,
        "candidate_occurrence_weighted_motif_recall": candidate_occurrences / occurrence_total if occurrence_total else 0.0,
        "selected_occurrence_weighted_motif_recall": selected_occurrences / occurrence_total if occurrence_total else 0.0,
        "candidate_unique_motif_recall": candidate_unique / unique_total if unique_total else 0.0,
        "selected_unique_motif_recall": selected_unique / unique_total if unique_total else 0.0,
        "mean_candidate_unique_motif_fraction_per_program": statistics.mean(r["candidate_unique_motif_fraction"] for r in rows) if rows else 0.0,
        "mean_selected_unique_motif_fraction_per_program": statistics.mean(r["selected_unique_motif_fraction"] for r in rows) if rows else 0.0,
        "per_program": rows,
        "interpretation": "Program any-hit rates are coarse. Occurrence-weighted and unique-motif recall quantify coverage more fully. These are structural diagnostics, not proof that synthesis will correctly reuse a motif.",
    }


def _median_runtime(fn, repetitions: int = 3) -> float:
    fn()  # warm-up is deliberately excluded
    samples = []
    for _ in range(repetitions):
        start = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - start) * 1000.0)
    return float(statistics.median(samples))


def run_seed(seed: int, heldout_limit: int | None = None) -> dict:
    if heldout_limit is not None and not 1 <= heldout_limit <= len(HELDOUT_PROGRAMS):
        raise ValueError("heldout_limit must be between 1 and the full held-out set")

    training_sets = []
    for index, program in enumerate(TRAIN_PROGRAMS):
        examples, _ = _examples(program, seed * 1009 + index, 6, 8)
        training_sets.append(examples)

    selection = _select_by_cross_task_utility(
        training_sets,
        max_depth=3,
        min_task_support=3,
        max_primitives=8,
    )
    library = selection["library"]
    motif_coverage = _heldout_motif_coverage(
        HELDOUT_PROGRAMS if heldout_limit is None else HELDOUT_PROGRAMS[:heldout_limit],
        selection["candidate_phrases"], selection["selected_phrases"],
    )
    serialization_start = time.perf_counter()
    serialized_library = json.dumps(library, sort_keys=True, separators=(",", ":")).encode("utf-8")
    serialization_ms = (time.perf_counter() - serialization_start) * 1000.0
    setup_ms = (
        float(selection["discovery_wall_ms"])
        + float(selection["selection_wall_ms"])
        + serialization_ms
    )

    programs = HELDOUT_PROGRAMS if heldout_limit is None else HELDOUT_PROGRAMS[:heldout_limit]
    baseline_exact = library_exact = baseline_solved = library_solved = 0
    baseline_ms = library_reuse_ms = 0.0
    baseline_candidates = library_candidates = 0
    per_task = []

    for index, program in enumerate(programs):
        examples, heldout = _examples(
            program, seed * 1000003 + 50000 + index, 6, 8
        )
        baseline = synthesize(examples, max_depth=3)
        learned = synthesize_with_library(examples, library, max_depth=2)
        baseline_solved += int(baseline.program is not None)
        library_solved += int(learned.program is not None)
        base_ok = baseline.program is not None and all(
            baseline.apply(x) == y for x, y in heldout
        )
        library_ok = learned.program is not None and all(
            learned.apply(x, library) == y for x, y in heldout
        )
        baseline_exact += int(base_ok)
        library_exact += int(library_ok)
        baseline_candidates += baseline.programs_examined
        library_candidates += learned.programs_examined

        base_time = _median_runtime(lambda: synthesize(examples, max_depth=3))
        library_time = _median_runtime(
            lambda: synthesize_with_library(examples, library, max_depth=2)
        )
        baseline_ms += base_time
        library_reuse_ms += library_time
        per_task.append({
            "program": list(program),
            "baseline_exact": bool(base_ok),
            "library_exact": bool(library_ok),
            "baseline_median_wall_ms": base_time,
            "library_median_wall_ms": library_time,
        })

    total = len(programs)
    baseline_end_to_end_ms = baseline_ms
    library_end_to_end_ms = setup_ms + library_reuse_ms
    saving = (
        (baseline_end_to_end_ms - library_end_to_end_ms) / baseline_end_to_end_ms
        if baseline_end_to_end_ms > 0 else None
    )
    per_task_saving = baseline_ms / total - library_reuse_ms / total
    break_even = (
        math.ceil(setup_ms / per_task_saving)
        if per_task_saving > 0 else None
    )
    return {
        "seed": seed,
        "training_programs": len(TRAIN_PROGRAMS),
        "heldout_unique_programs": total,
        "training_examples_per_program": 6,
        "heldout_examples_per_program": 8,
        "learned_primitives": {name: list(body) for name, body in library.items()},
        "learned_primitive_count": len(library),
        "heldout_motif_coverage_diagnostic": motif_coverage,
        "library_storage_bytes": len(serialized_library),
        "discovery_wall_ms": float(selection["discovery_wall_ms"]),
        "selection_wall_ms": float(selection["selection_wall_ms"]),
        "serialization_wall_ms": serialization_ms,
        "total_setup_wall_ms": setup_ms,
        "baseline": {
            "solved": baseline_solved,
            "exact": baseline_exact,
            "exact_rate": baseline_exact / total,
            "mean_candidates_examined": baseline_candidates / total,
            "reuse_wall_ms": baseline_ms,
            "end_to_end_wall_ms": baseline_end_to_end_ms,
        },
        "cross_task_utility": {
            "solved": library_solved,
            "exact": library_exact,
            "exact_rate": library_exact / total,
            "mean_candidates_examined": library_candidates / total,
            "reuse_wall_ms": library_reuse_ms,
            "end_to_end_wall_ms": library_end_to_end_ms,
            "end_to_end_wall_saving_fraction": saving,
            "break_even_reuses": break_even,
        },
        "per_task": per_task,
    }


def summarize(rows: Sequence[dict], bootstrap_replicates: int = BOOTSTRAP_REPLICATES) -> dict:
    if len(rows) < 2 or bootstrap_replicates < 1000:
        raise ValueError("at least two seeds and 1000 bootstrap replicates are required")
    base = np.asarray([row["baseline"]["exact_rate"] for row in rows], dtype=float)
    library = np.asarray([row["cross_task_utility"]["exact_rate"] for row in rows], dtype=float)
    saving = np.asarray([
        row["cross_task_utility"]["end_to_end_wall_saving_fraction"] for row in rows
    ], dtype=float)
    rng = np.random.default_rng(20281223)
    indices = rng.integers(0, len(rows), size=(bootstrap_replicates, len(rows)))

    def interval(values):
        draws = values[indices].mean(axis=1)
        low, high = np.quantile(draws, [0.025, 0.975])
        return [float(low), float(high)]

    return {
        "seed_count": len(rows),
        "heldout_unique_programs": rows[0]["heldout_unique_programs"],
        "heldout_task_seed_units": sum(row["heldout_unique_programs"] for row in rows),
        "baseline_mean_exact_rate": float(base.mean()),
        "baseline_seed_bootstrap_95_ci": interval(base),
        "cross_task_utility_mean_exact_rate": float(library.mean()),
        "cross_task_utility_seed_bootstrap_95_ci": interval(library),
        "paired_exact_delta_mean": float((library - base).mean()),
        "paired_exact_delta_seed_bootstrap_95_ci": interval(library - base),
        "seeds_at_or_above_95_percent": int(np.sum(library >= 0.95)),
        "mean_end_to_end_cost_saving_fraction": float(saving.mean()),
        "end_to_end_cost_saving_seed_bootstrap_95_ci": interval(saving),
        "median_setup_wall_ms": float(statistics.median(
            row["total_setup_wall_ms"] for row in rows
        )),
        "median_break_even_reuses": float(statistics.median(
            row["cross_task_utility"]["break_even_reuses"]
            for row in rows
            if row["cross_task_utility"]["break_even_reuses"] is not None
        )) if any(row["cross_task_utility"]["break_even_reuses"] is not None for row in rows) else None,
        "acceptance_floor": 0.95,
        "interpretation": (
            "This tests one predeclared cross-task-utility selector on the original "
            "204 distinct held-out programs. It remains exploratory until the complete "
            "30-seed artifact is inspected; it does not replace the frozen primary result."
        ),
    }


def run_many(seeds: Sequence[int] = DEFAULT_SEEDS) -> dict:
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        raise ValueError("at least two unique seeds are required")
    rows = [run_seed(seed) for seed in seeds]
    return {
        "protocol": {
            "seeds": list(seeds),
            "independent_seed_count": len(seeds),
            "training_programs_per_seed": len(TRAIN_PROGRAMS),
            "unique_heldout_programs_per_seed": len(HELDOUT_PROGRAMS),
            "training_examples_per_program": 6,
            "heldout_examples_per_program": 8,
            "dsl_operator_count": 9,
            "heldout_program_depth": 3,
            "library_search_depth": 2,
            "selector": "greedy cross-task utility; retain a macro only when it increases distinct training tasks solved at depth two",
            "baseline": "conventional breadth-first enumerative synthesis to depth three",
            "bootstrap_unit": "independent seed",
            "bootstrap_replicates": BOOTSTRAP_REPLICATES,
            "frozen_g2_primary_result_unchanged": True,
        },
        "summary": summarize(rows),
        "per_seed": rows,
        "scope_warning": (
            "The DSL and operator semantics are supplied. Held-out programs are 204 "
            "distinct three-operator compositions from the benchmark's predeclared "
            "motif family; this is not open-world primitive invention."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=list(DEFAULT_SEEDS))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run_many(tuple(args.seeds))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
