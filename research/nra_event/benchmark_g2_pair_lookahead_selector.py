"""G2 pair-lookahead selector: exhaustive 0/1/2-macro search on a predeclared candidate shortlist.

This tests whether the greedy selector stops too early because a useful
second macro has no immediate single-macro utility gain. Candidate phrases
come only from training tasks; held-out tasks are never used in selection.
"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path
from typing import Sequence

import numpy as np

from research.nra_event.benchmark_cross_task_utility_library import (
    _candidate_phrases,
    _training_utility,
    _select_by_cross_task_utility,
)
from research.nra_event.benchmark_g2_support_ranked_selector import _ci
from research.nra_event.benchmark_g2_unseen_compositions import HELDOUT_PROGRAMS, _examples
from research.nra_event.benchmark_shared_mechanism_discovery import MOTIFS, TAILS, _task_grid
from research.nra_event.program_induction import synthesize
from research.nra_event.program_library_synthesis import synthesize_with_library

DEFAULT_SEEDS = tuple(range(20261201, 20261231))
CANDIDATE_SHORTLIST_SIZE = 12


def _pair_lookahead(task_examples, *, shortlist_size: int = CANDIDATE_SHORTLIST_SIZE):
    discovery_started = time.perf_counter()
    discovery_cpu_started = time.process_time()
    phrases, examined, candidate_counts, report = _candidate_phrases(
        task_examples, max_depth=3, min_task_support=3
    )
    discovery_ms = (time.perf_counter() - discovery_started) * 1000.0
    discovery_cpu_ms = (time.process_time() - discovery_cpu_started) * 1000.0
    support = report["phrase_support"]
    ranked = sorted(phrases, key=lambda p: (-support["/".join(p)], tuple(p)))
    shortlist = ranked[:shortlist_size]

    search_started = time.perf_counter()
    search_cpu_started = time.process_time()
    baseline = _training_utility(task_examples, {})
    best = {"phrases": tuple(), "utility": baseline}
    evaluations = 1
    evaluated = []
    # Evaluate every singleton and unordered pair in the fixed shortlist.
    subsets = [(phrase,) for phrase in shortlist]
    subsets.extend(
        (shortlist[i], shortlist[j])
        for i in range(len(shortlist))
        for j in range(i + 1, len(shortlist))
    )
    for subset in subsets:
        library = {f"macro_{i}": body for i, body in enumerate(subset)}
        utility = _training_utility(task_examples, library)
        evaluations += 1
        evaluated.append((subset, utility))
        key = (utility["solved"], -utility["candidates_examined"], -len(subset))
        best_key = (
            best["utility"]["solved"],
            -best["utility"]["candidates_examined"],
            -len(best["phrases"]),
        )
        if key > best_key:
            best = {"phrases": subset, "utility": utility}

    search_ms = (time.perf_counter() - search_started) * 1000.0
    search_cpu_ms = (time.process_time() - search_cpu_started) * 1000.0
    library = {f"macro_{i}": body for i, body in enumerate(best["phrases"])}
    return {
        "library": library,
        "selected_phrases": [list(p) for p in best["phrases"]],
        "candidate_phrase_count": len(phrases),
        "shortlist_size": len(shortlist),
        "shortlist_phrases": [list(p) for p in shortlist],
        "candidate_programs_examined": examined,
        "candidate_counts_per_task": candidate_counts,
        "training_baseline_solved": baseline["solved"],
        "training_selected_solved": best["utility"]["solved"],
        "training_selected_candidate_evaluations": best["utility"]["candidates_examined"],
        "subset_evaluations": evaluations,
        "discovery_wall_ms": discovery_ms,
        "discovery_cpu_ms": discovery_cpu_ms,
        "search_wall_ms": search_ms,
        "search_cpu_ms": search_cpu_ms,
        "total_selection_wall_ms": discovery_ms + search_ms,
        "total_selection_cpu_ms": discovery_cpu_ms + search_cpu_ms,
        "library": library,
    }



def _break_even_reuse_tasks(setup_cost_ms: float, direct_per_task_ms: float, reused_per_task_ms: float):
    """Smallest integer reuse count that repays setup cost; None if no per-task saving."""
    values = (setup_cost_ms, direct_per_task_ms, reused_per_task_ms)
    if any(not isinstance(value, (int, float)) or isinstance(value, bool) or not np.isfinite(value) for value in values):
        raise ValueError("costs must be finite numeric values")
    if setup_cost_ms < 0 or direct_per_task_ms < 0 or reused_per_task_ms < 0:
        raise ValueError("costs must be non-negative")
    saving = direct_per_task_ms - reused_per_task_ms
    if saving <= 0:
        return None
    return int(np.ceil(setup_cost_ms / saving)) if setup_cost_ms else 0



def run(seeds: Sequence[int] = DEFAULT_SEEDS, *, shortlist_size: int = CANDIDATE_SHORTLIST_SIZE) -> dict:
    if len(seeds) < 10 or len(set(seeds)) != len(seeds):
        raise ValueError("at least ten unique seeds required")
    if type(shortlist_size) is not int or not 2 <= shortlist_size <= 24:
        raise ValueError("shortlist_size must be an integer from 2 through 24")

    train_pairs, held_pairs = _task_grid()
    rows = []
    for seed in seeds:
        training = []
        for index, (mi, ti) in enumerate(train_pairs):
            program = MOTIFS[mi] + (TAILS[ti],)
            examples, _ = _examples(program, seed + index, train_count=6)
            training.append(examples)
        selected = _pair_lookahead(training, shortlist_size=shortlist_size)
        greedy = _select_by_cross_task_utility(
            training, max_depth=3, min_task_support=3, max_primitives=8
        )
        methods = {
            "direct_depth3": {"exact": 0, "solved": 0},
            "greedy_utility": {"exact": 0, "solved": 0},
            "pair_lookahead": {"exact": 0, "solved": 0},
        }
        for index, (mi, ti) in enumerate(held_pairs):
            program = MOTIFS[mi] + (TAILS[ti],)
            examples, heldout = _examples(program, seed + 1000 + index, train_count=6)
            results = {
                "direct_depth3": (synthesize(examples, max_depth=3), {}),
                "greedy_utility": (
                    synthesize_with_library(examples, greedy["library"], max_depth=2),
                    greedy["library"],
                ),
                "pair_lookahead": (
                    synthesize_with_library(examples, selected["library"], max_depth=2),
                    selected["library"],
                ),
            }
            for name, (result, library) in results.items():
                solved = result.program is not None
                exact = solved and all(
                    (result.apply(x, library) if library else result.apply(x)) == y
                    for x, y in heldout
                )
                methods[name]["solved"] += int(solved)
                methods[name]["exact"] += int(exact)
        rows.append({
            "seed": int(seed),
            "candidate_phrase_count": selected["candidate_phrase_count"],
            "shortlist_size": selected["shortlist_size"],
            "subset_evaluations": selected["subset_evaluations"],
            "selected_phrases": selected["selected_phrases"],
            "training_solved_before": selected["training_baseline_solved"],
            "training_solved_after": selected["training_selected_solved"],
            "greedy_training_solved_after": greedy["final_training_utility"]["solved"],
            "discovery_wall_ms": selected["discovery_wall_ms"],
            "discovery_cpu_ms": selected["discovery_cpu_ms"],
            "pair_search_wall_ms": selected["search_wall_ms"],
            "pair_search_cpu_ms": selected["search_cpu_ms"],
            "pair_selection_total_wall_ms": selected["total_selection_wall_ms"],
            "pair_selection_total_cpu_ms": selected["total_selection_cpu_ms"],
            "greedy_selected_macro_count": len(greedy["selected_phrases"]),
            "pair_selected_macro_count": len(selected["selected_phrases"]),
            "heldout": methods,
        })

    summaries = {}
    for name in ("direct_depth3", "greedy_utility", "pair_lookahead"):
        per_seed = [row["heldout"][name]["exact"] / len(held_pairs) for row in rows]
        summaries[name] = {
            "mean_exact_rate": float(np.mean(per_seed)),
            "seed_cluster_95_ci": _ci(per_seed, 20261700 + len(name)),
            "per_seed_exact_rate": per_seed,
        }
    return {
        "protocol": {
            "seeds": list(seeds),
            "seed_count": len(seeds),
            "training_tasks_per_seed": len(train_pairs),
            "heldout_compositions_per_seed": len(held_pairs),
            "candidate_shortlist_size": shortlist_size,
            "subset_search": "all singleton and unordered pair subsets from top support-ranked training-only shortlist",
            "tie_break": "maximize solved training tasks, then minimize candidate evaluations, then minimize macro count",
            "heldout_used_for_selection": False,
            "frozen_track2_threshold_changed": False,
        },
        "summaries": summaries,
        "per_seed": rows,
        "scope_warning": "Synthetic supplied nine-operator DSL only; pair lookahead tests greedy stopping behavior, not open-world primitive invention.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=list(DEFAULT_SEEDS))
    parser.add_argument("--shortlist-size", type=int, default=CANDIDATE_SHORTLIST_SIZE)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(tuple(args.seeds), shortlist_size=args.shortlist_size)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(result["summaries"], indent=2))
