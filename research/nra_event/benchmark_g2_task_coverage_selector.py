"""G2 experiment: greedy task-coverage macro selection.

Candidates are discovered from training examples only. Selection greedily covers
as many distinct training tasks as possible, breaking ties by distinct-task
support and then lexical order. Held-out tasks never enter selection.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Sequence

import numpy as np

from research.nra_event.benchmark_cross_task_utility_library import (
    _candidate_phrases,
    _select_by_cross_task_utility,
)
from research.nra_event.benchmark_g2_support_ranked_selector import (
    _ci,
    _evaluate_method,
)
from research.nra_event.benchmark_g2_cross_task_utility_generalization import (
    _heldout_motif_coverage,
)
from research.nra_event.benchmark_g2_unseen_compositions import (
    HELDOUT_PROGRAMS,
    TRAIN_PROGRAMS,
    _examples,
)
from research.nra_event.program_candidate_induction import enumerate_matching_programs

DEFAULT_SEEDS = tuple(range(20261201, 20261231))


def _select_by_task_coverage(
    task_examples, *, max_depth=3, min_task_support=3, max_primitives=8
):
    started = time.perf_counter()
    phrases, examined, candidate_counts, report = _candidate_phrases(
        task_examples, max_depth=max_depth, min_task_support=min_task_support
    )
    phrase_tasks: dict[tuple[str, ...], set[int]] = {}
    for task_index, examples in enumerate(task_examples):
        candidates, _, _ = enumerate_matching_programs(examples, max_depth=max_depth)
        for candidate in candidates:
            for start in range(len(candidate) - 1):
                phrase = tuple(candidate[start : start + 2])
                phrase_tasks.setdefault(phrase, set()).add(task_index)

    phrase_tasks = {
        phrase: tasks
        for phrase, tasks in phrase_tasks.items()
        if len(tasks) >= min_task_support
    }
    candidate_set = set(phrases)
    if candidate_set != set(phrase_tasks):
        raise AssertionError("task-level phrase support disagrees with candidate discovery")
    support = report["phrase_support"]
    uncovered = set(range(len(task_examples)))
    selected = []
    trace = []
    remaining = set(phrases)
    while remaining and len(selected) < max_primitives:
        ranked = sorted(
            remaining,
            key=lambda phrase: (
                -len(phrase_tasks[phrase] & uncovered),
                -support["/".join(phrase)],
                tuple(phrase),
            ),
        )
        best = ranked[0]
        newly_covered = phrase_tasks[best] & uncovered
        if not newly_covered:
            break
        selected.append(best)
        remaining.remove(best)
        uncovered.difference_update(newly_covered)
        trace.append({
            "phrase": list(best),
            "new_training_tasks_covered": len(newly_covered),
            "total_training_tasks_covered": len(task_examples) - len(uncovered),
            "distinct_task_support": support["/".join(best)],
        })

    library = {f"macro_{i}": tuple(phrase) for i, phrase in enumerate(selected)}
    return {
        "library": library,
        "candidate_phrases": phrases,
        "selected_phrases": selected,
        "support": support,
        "phrase_tasks": phrase_tasks,
        "candidate_programs_examined": examined,
        "candidate_counts_per_task": candidate_counts,
        "selection_trace": trace,
        "training_task_coverage": len(task_examples) - len(uncovered),
        "training_task_coverage_rate": (len(task_examples) - len(uncovered)) / len(task_examples),
        "discovery_and_selection_wall_ms": (time.perf_counter() - started) * 1000.0,
    }


def run(seeds: Sequence[int] = DEFAULT_SEEDS, *, heldout_limit=None) -> dict:
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        raise ValueError("at least two unique seeds are required")
    if heldout_limit is not None and not 1 <= heldout_limit <= len(HELDOUT_PROGRAMS):
        raise ValueError("heldout_limit outside the held-out task range")
    rows = []
    selected_programs = HELDOUT_PROGRAMS if heldout_limit is None else HELDOUT_PROGRAMS[:heldout_limit]
    for seed in seeds:
        task_examples = []
        for index, program in enumerate(TRAIN_PROGRAMS):
            examples, _ = _examples(program, seed * 1009 + index, 6, 8)
            task_examples.append(examples)
        selection = _select_by_task_coverage(
            task_examples, max_depth=3, min_task_support=3, max_primitives=8
        )
        utility = _select_by_cross_task_utility(
            task_examples, max_depth=3, min_task_support=3, max_primitives=8
        )
        baseline = _evaluate_method(selected_programs, seed)
        coverage_result = _evaluate_method(selected_programs, seed, library=selection["library"])
        utility_result = _evaluate_method(selected_programs, seed, library=utility["library"])
        coverage = _heldout_motif_coverage(
            selected_programs, selection["candidate_phrases"], selection["selected_phrases"]
        )
        utility_coverage = _heldout_motif_coverage(
            selected_programs, utility["candidate_phrases"], utility["selected_phrases"]
        )
        rows.append({
            "seed": seed,
            "selected_library": {k: list(v) for k, v in selection["library"].items()},
            "selected_phrases": [list(p) for p in selection["selected_phrases"]],
            "selection_trace": selection["selection_trace"],
            "training_task_coverage": selection["training_task_coverage"],
            "training_task_coverage_rate": selection["training_task_coverage_rate"],
            "candidate_phrase_count": len(selection["candidate_phrases"]),
            "candidate_programs_examined": selection["candidate_programs_examined"],
            "setup_wall_ms": selection["discovery_and_selection_wall_ms"],
            "baseline": baseline,
            "task_coverage": coverage_result,
            "utility_greedy": utility_result,
            "heldout_motif_coverage": coverage,
            "utility_greedy_motif_coverage": utility_coverage,
        })

    base_rates = [r["baseline"]["exact_rate"] for r in rows]
    coverage_rates = [r["task_coverage"]["exact_rate"] for r in rows]
    utility_rates = [r["utility_greedy"]["exact_rate"] for r in rows]
    deltas = [a - b for a, b in zip(coverage_rates, base_rates)]
    coverage_minus_utility = [a - b for a, b in zip(coverage_rates, utility_rates)]
    return {
        "protocol": {
            "seeds": list(seeds),
            "seed_count": len(seeds),
            "training_programs_per_seed": len(TRAIN_PROGRAMS),
            "heldout_programs_per_seed": len(selected_programs),
            "candidate_generation": "training examples only; depth 3; minimum support 3 distinct training tasks",
            "selection": "greedy maximum marginal coverage of distinct training tasks; tie-break by total distinct-task support then lexical order; top 8",
            "heldout_never_used_for_selection": True,
            "bootstrap_unit": "independent seed",
            "bootstrap_replicates": 20000,
            "primary_metric": "exact heldout program success on all eight heldout examples",
        },
        "summary": {
            "baseline_mean_exact_rate": float(np.mean(base_rates)),
            "baseline_seed_cluster_95_ci": _ci(base_rates, 20261301),
            "task_coverage_mean_exact_rate": float(np.mean(coverage_rates)),
            "task_coverage_seed_cluster_95_ci": _ci(coverage_rates, 20261302),
            "utility_greedy_mean_exact_rate": float(np.mean(utility_rates)),
            "utility_greedy_seed_cluster_95_ci": _ci(utility_rates, 20261303),
            "paired_delta_task_coverage_minus_baseline": float(np.mean(deltas)),
            "paired_delta_seed_cluster_95_ci": _ci(deltas, 20261304),
            "paired_delta_task_coverage_minus_utility": float(np.mean(coverage_minus_utility)),
            "task_coverage_minus_utility_seed_cluster_95_ci": _ci(coverage_minus_utility, 20261305),
            "mean_training_task_coverage_rate": float(np.mean([r["training_task_coverage_rate"] for r in rows])),
            "mean_selected_unique_motif_recall": float(np.mean([r["heldout_motif_coverage"]["selected_unique_motif_recall"] for r in rows])),
            "mean_candidate_pool_unique_motif_recall": float(np.mean([r["heldout_motif_coverage"]["candidate_unique_motif_recall"] for r in rows])),
            "mean_selected_library_coverage_rate": float(np.mean([r["heldout_motif_coverage"]["selected_library_coverage_rate"] for r in rows])),
        },
        "per_seed": rows,
        "scope_warning": "Synthetic supplied nine-operator DSL and predeclared held-out motif family only; no open-world primitive invention is tested.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=list(DEFAULT_SEEDS))
    parser.add_argument("--heldout-limit", type=int, default=None)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(tuple(args.seeds), heldout_limit=args.heldout_limit)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], indent=2))
