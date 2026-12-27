"""G2 experiment: training-support-ranked macro selection.

Unlike the utility-greedy selector, this method ranks training-discovered
phrases by the number of distinct training tasks supporting each phrase.
Held-out tasks are never used for candidate generation or selection.
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path
from typing import Sequence

import numpy as np

from research.nra_event.benchmark_cross_task_utility_library import _candidate_phrases, _select_by_cross_task_utility
from research.nra_event.benchmark_g2_cross_task_utility_generalization import _heldout_motif_coverage
from research.nra_event.benchmark_g2_unseen_compositions import (
    HELDOUT_PROGRAMS, TRAIN_PROGRAMS, _examples,
)
from research.nra_event.program_induction import synthesize
from research.nra_event.program_library_synthesis import synthesize_with_library

DEFAULT_SEEDS = tuple(range(20261201, 20261231))
BOOTSTRAP_REPLICATES = 20_000


def _select_by_training_support(task_examples, *, max_depth=3, min_task_support=3, max_primitives=8):
    started = time.perf_counter()
    phrases, examined, candidate_counts, report = _candidate_phrases(
        task_examples, max_depth=max_depth, min_task_support=min_task_support
    )
    support = report["phrase_support"]
    ranked = sorted(
        phrases,
        key=lambda phrase: (-support["/".join(phrase)], tuple(phrase)),
    )
    selected = ranked[:max_primitives]
    library = {f"macro_{i}": tuple(phrase) for i, phrase in enumerate(selected)}
    discovery_ms = (time.perf_counter() - started) * 1000.0
    return {
        "library": library,
        "candidate_phrases": phrases,
        "selected_phrases": selected,
        "support": support,
        "candidate_programs_examined": examined,
        "candidate_counts_per_task": candidate_counts,
        "discovery_and_selection_wall_ms": discovery_ms,
    }


def _evaluate_method(programs, seed, library=None, heldout_limit=None):
    selected = programs if heldout_limit is None else programs[:heldout_limit]
    exact = solved = candidates = 0
    wall_ms = 0.0
    per_task = []
    for index, program in enumerate(selected):
        examples, heldout = _examples(program, seed * 1000003 + 50000 + index, 6, 8)
        start = time.perf_counter()
        result = (
            synthesize(examples, max_depth=3)
            if library is None
            else synthesize_with_library(examples, library, max_depth=2)
        )
        wall_ms += (time.perf_counter() - start) * 1000.0
        ok = result.program is not None and all(
            (result.apply(x) if library is None else result.apply(x, library)) == y
            for x, y in heldout
        )
        solved += int(result.program is not None)
        exact += int(ok)
        candidates += result.programs_examined
        per_task.append({"program": list(program), "solved": result.program is not None, "exact": bool(ok)})
    return {
        "heldout": len(selected),
        "solved": solved,
        "exact": exact,
        "exact_rate": exact / len(selected) if selected else 0.0,
        "mean_candidates_examined": candidates / len(selected) if selected else 0.0,
        "reuse_wall_ms": wall_ms,
        "per_task": per_task,
    }


def _ci(values, seed):
    arr = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    draws = arr[rng.integers(0, len(arr), size=(BOOTSTRAP_REPLICATES, len(arr)))].mean(axis=1)
    return [float(x) for x in np.quantile(draws, [0.025, 0.975])]


def run(seeds: Sequence[int] = DEFAULT_SEEDS, *, heldout_limit=None) -> dict:
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        raise ValueError("at least two unique seeds are required")
    if heldout_limit is not None and not 1 <= heldout_limit <= len(HELDOUT_PROGRAMS):
        raise ValueError("heldout_limit outside the held-out task range")
    rows = []
    for seed in seeds:
        task_examples = []
        for index, program in enumerate(TRAIN_PROGRAMS):
            examples, _ = _examples(program, seed * 1009 + index, 6, 8)
            task_examples.append(examples)
        selection = _select_by_training_support(
            task_examples, max_depth=3, min_task_support=3, max_primitives=8
        )
        library = selection["library"]
        utility_selection = _select_by_cross_task_utility(task_examples, max_depth=3, min_task_support=3, max_primitives=8)
        utility_library = utility_selection["library"]
        selected_programs = HELDOUT_PROGRAMS if heldout_limit is None else HELDOUT_PROGRAMS[:heldout_limit]
        base = _evaluate_method(selected_programs, seed)
        reused = _evaluate_method(selected_programs, seed, library=library)
        utility_reused = _evaluate_method(selected_programs, seed, library=utility_library)
        coverage = _heldout_motif_coverage(selected_programs, selection["candidate_phrases"], selection["selected_phrases"])
        utility_coverage = _heldout_motif_coverage(selected_programs, utility_selection["candidate_phrases"], utility_selection["selected_phrases"])
        serialization_started = time.perf_counter()
        serialized = json.dumps(library, sort_keys=True, separators=(",", ":")).encode()
        serialization_ms = (time.perf_counter() - serialization_started) * 1000.0
        utility_serialization_started = time.perf_counter()
        utility_serialized = json.dumps(utility_library, sort_keys=True, separators=(",", ":")).encode()
        utility_serialization_ms = (time.perf_counter() - utility_serialization_started) * 1000.0
        setup_ms = selection["discovery_and_selection_wall_ms"] + serialization_ms
        utility_setup_ms = float(utility_selection["discovery_wall_ms"]) + float(utility_selection["selection_wall_ms"]) + utility_serialization_ms
        total_reuse_ms = setup_ms + reused["reuse_wall_ms"]
        utility_total_reuse_ms = utility_setup_ms + utility_reused["reuse_wall_ms"]
        saving = (base["reuse_wall_ms"] - total_reuse_ms) / base["reuse_wall_ms"] if base["reuse_wall_ms"] else None
        utility_saving = (base["reuse_wall_ms"] - utility_total_reuse_ms) / base["reuse_wall_ms"] if base["reuse_wall_ms"] else None
        rows.append({
            "seed": seed,
            "selected_library": {name: list(body) for name, body in library.items()},
            "utility_greedy_library": {name: list(body) for name, body in utility_library.items()},
            "candidate_phrase_count": len(selection["candidate_phrases"]),
            "selected_phrase_support": {"/".join(phrase): selection["support"]["/".join(phrase)] for phrase in selection["selected_phrases"]},
            "candidate_programs_examined": selection["candidate_programs_examined"],
            "library_storage_bytes": len(serialized),
            "utility_greedy_library_storage_bytes": len(utility_serialized),
            "setup_wall_ms": setup_ms,
            "utility_greedy_setup_wall_ms": utility_setup_ms,
            "baseline": base,
            "support_ranked": reused,
            "utility_greedy": utility_reused,
            "end_to_end_wall_saving_fraction": saving,
            "utility_greedy_end_to_end_wall_saving_fraction": utility_saving,
            "heldout_motif_coverage": coverage,
            "utility_greedy_motif_coverage": utility_coverage,
        })
    baseline_rates = [row["baseline"]["exact_rate"] for row in rows]
    reuse_rates = [row["support_ranked"]["exact_rate"] for row in rows]
    utility_rates = [row["utility_greedy"]["exact_rate"] for row in rows]
    deltas = [reuse - baseline for reuse, baseline in zip(reuse_rates, baseline_rates)]
    support_minus_utility = [support - utility for support, utility in zip(reuse_rates, utility_rates)]
    savings = [
        row["end_to_end_wall_saving_fraction"]
        for row in rows
        if row["end_to_end_wall_saving_fraction"] is not None
    ]
    utility_savings = [
        row["utility_greedy_end_to_end_wall_saving_fraction"]
        for row in rows
        if row["utility_greedy_end_to_end_wall_saving_fraction"] is not None
    ]
    return {
        "protocol": {
            "seeds": list(seeds),
            "seed_count": len(seeds),
            "training_programs_per_seed": len(TRAIN_PROGRAMS),
            "heldout_programs_per_seed": heldout_limit or len(HELDOUT_PROGRAMS),
            "candidate_generation": "training examples only; depth 3; minimum support 3 distinct training tasks",
            "selection": "top 8 two-operator phrases by distinct training-task support; deterministic lexical tie-break",
            "baseline": "conventional breadth-first synthesis at depth 3",
            "reuse": "support-ranked macro library at depth 2",
            "primary_metric": "exact heldout program success (all eight heldout examples correct)",
            "bootstrap_unit": "independent seed",
            "bootstrap_replicates": BOOTSTRAP_REPLICATES,
            "heldout_never_used_for_selection": True,
            "timing_note": "Single-pass per-task wall timings are descriptive only; no timing repetitions or cost-gate inference are claimed."
        },
        "summary": {
            "baseline_mean_exact_rate": float(np.mean(baseline_rates)),
            "baseline_seed_cluster_95_ci": _ci(baseline_rates, 20261251),
            "support_ranked_mean_exact_rate": float(np.mean(reuse_rates)),
            "support_ranked_seed_cluster_95_ci": _ci(reuse_rates, 20261252),
            "utility_greedy_mean_exact_rate": float(np.mean(utility_rates)),
            "utility_greedy_seed_cluster_95_ci": _ci(utility_rates, 20261254),
            "paired_delta_support_minus_utility_greedy": float(np.mean(support_minus_utility)),
            "support_minus_utility_seed_cluster_95_ci": _ci(support_minus_utility, 20261255),
            "paired_delta_support_minus_baseline": float(np.mean(deltas)),
            "paired_delta_seed_cluster_95_ci": _ci(deltas, 20261253),
            "seeds_at_or_above_95_percent": int(sum(x >= 0.95 for x in reuse_rates)),
            "mean_end_to_end_wall_saving_fraction": float(np.mean(savings)) if savings else None,
            "mean_utility_greedy_end_to_end_wall_saving_fraction": float(np.mean(utility_savings)) if utility_savings else None,
            "mean_utility_greedy_motif_recall": float(np.mean([row["utility_greedy_motif_coverage"]["selected_unique_motif_recall"] for row in rows])),
            "mean_selected_motif_recall": float(np.mean([row["heldout_motif_coverage"]["selected_unique_motif_recall"] for row in rows])),
            "mean_candidate_pool_motif_recall": float(np.mean([row["heldout_motif_coverage"]["candidate_unique_motif_recall"] for row in rows])),
            "mean_selected_library_coverage_rate": float(np.mean([row["heldout_motif_coverage"]["selected_library_coverage_rate"] for row in rows])),
        },
        "per_seed": rows,
        "scope_warning": "Supplied nine-operator DSL and predeclared held-out motif family only; this tests selector choice, not open-world primitive invention.",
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
