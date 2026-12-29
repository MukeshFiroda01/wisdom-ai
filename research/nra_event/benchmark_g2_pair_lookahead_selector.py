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

        order_rng = random.Random(int(seed) ^ 0x5A17C0DE)
        selector_execution_order = ["pair_lookahead", "greedy_utility"]
        order_rng.shuffle(selector_execution_order)
        selector_costs = {}
        selected = None
        greedy = None
        for selector_name in selector_execution_order:
            selector_wall_started = time.perf_counter()
            selector_cpu_started = time.process_time()
            if selector_name == "pair_lookahead":
                selected = _pair_lookahead(training, shortlist_size=shortlist_size)
            else:
                greedy = _select_by_cross_task_utility(
                    training, max_depth=3, min_task_support=3, max_primitives=8
                )
            selector_costs[selector_name] = (
                (time.perf_counter() - selector_wall_started) * 1000.0,
                (time.process_time() - selector_cpu_started) * 1000.0,
            )
        assert selected is not None and greedy is not None
        pair_selection_wall_ms, pair_selection_cpu_ms = selector_costs["pair_lookahead"]
        greedy_selection_wall_ms, greedy_selection_cpu_ms = selector_costs["greedy_utility"]

        methods = {
            name: {
                "exact": 0, "solved": 0, "inference_wall_ms": 0.0,
                "inference_cpu_ms": 0.0, "search_nodes": 0,
            }
            for name in ("direct_depth3", "greedy_utility", "pair_lookahead")
        }
        execution_orders = []
        for index, (mi, ti) in enumerate(held_pairs):
            program = MOTIFS[mi] + (TAILS[ti],)
            examples, heldout = _examples(program, seed + 1000 + index, train_count=6)
            method_order = ["direct_depth3", "greedy_utility", "pair_lookahead"]
            order_rng.shuffle(method_order)
            execution_orders.append(method_order)
            for name in method_order:
                wall_started = time.perf_counter()
                cpu_started = time.process_time()
                if name == "direct_depth3":
                    result = synthesize(examples, max_depth=3)
                    library = {}
                elif name == "greedy_utility":
                    library = greedy["library"]
                    result = synthesize_with_library(examples, library, max_depth=2)
                else:
                    library = selected["library"]
                    result = synthesize_with_library(examples, library, max_depth=2)
                solved = result.program is not None
                if name == "direct_depth3":
                    exact = solved and all(result.apply(x) == y for x, y in heldout)
                else:
                    exact = solved and all(
                        result.apply(x, library) == y for x, y in heldout
                    )
                methods[name]["inference_wall_ms"] += (time.perf_counter() - wall_started) * 1000.0
                methods[name]["inference_cpu_ms"] += (time.process_time() - cpu_started) * 1000.0
                methods[name]["search_nodes"] += result.programs_examined
                methods[name]["solved"] += int(solved)
                methods[name]["exact"] += int(exact)

        selection_costs = {
            "direct_depth3": (0.0, 0.0),
            "greedy_utility": (greedy_selection_wall_ms, greedy_selection_cpu_ms),
            "pair_lookahead": (pair_selection_wall_ms, pair_selection_cpu_ms),
        }
        for name, metrics in methods.items():
            selection_wall, selection_cpu = selection_costs[name]
            metrics["selection_wall_ms"] = selection_wall
            metrics["selection_cpu_ms"] = selection_cpu
            metrics["end_to_end_wall_ms"] = selection_wall + metrics["inference_wall_ms"]
            metrics["end_to_end_cpu_ms"] = selection_cpu + metrics["inference_cpu_ms"]
            metrics["end_to_end_wall_ms_per_heldout_task"] = (
                metrics["end_to_end_wall_ms"] / len(held_pairs)
            )
            metrics["end_to_end_cpu_ms_per_heldout_task"] = (
                metrics["end_to_end_cpu_ms"] / len(held_pairs)
            )
        direct = methods["direct_depth3"]
        for name, metrics in methods.items():
            metrics["end_to_end_wall_saving_vs_direct"] = (
                (direct["end_to_end_wall_ms"] - metrics["end_to_end_wall_ms"])
                / direct["end_to_end_wall_ms"]
                if direct["end_to_end_wall_ms"] else 0.0
            )
            metrics["end_to_end_cpu_saving_vs_direct"] = (
                (direct["end_to_end_cpu_ms"] - metrics["end_to_end_cpu_ms"])
                / direct["end_to_end_cpu_ms"]
                if direct["end_to_end_cpu_ms"] else 0.0
            )
            metrics["break_even_reuse_tasks_wall_vs_direct"] = _break_even_reuse_tasks(
                metrics["selection_wall_ms"],
                direct["inference_wall_ms"] / len(held_pairs),
                metrics["inference_wall_ms"] / len(held_pairs),
            )
            metrics["break_even_reuse_tasks_cpu_vs_direct"] = _break_even_reuse_tasks(
                metrics["selection_cpu_ms"],
                direct["inference_cpu_ms"] / len(held_pairs),
                metrics["inference_cpu_ms"] / len(held_pairs),
            )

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
            "greedy_selection_wall_ms": greedy_selection_wall_ms,
            "greedy_selection_cpu_ms": greedy_selection_cpu_ms,
            "pair_selection_external_wall_ms": pair_selection_wall_ms,
            "pair_selection_external_cpu_ms": pair_selection_cpu_ms,
            "selector_execution_order": selector_execution_order,
            "greedy_selected_macro_count": len(greedy["selected_phrases"]),
            "pair_selected_macro_count": len(selected["selected_phrases"]),
            "method_execution_orders": execution_orders,
            "heldout": methods,
        })

    summaries = {}
    for name in ("direct_depth3", "greedy_utility", "pair_lookahead"):
        per_seed = [row["heldout"][name]["exact"] / len(held_pairs) for row in rows]
        wall_saving = [row["heldout"][name]["end_to_end_wall_saving_vs_direct"] for row in rows]
        cpu_saving = [row["heldout"][name]["end_to_end_cpu_saving_vs_direct"] for row in rows]
        break_even_wall = [
            row["heldout"][name]["break_even_reuse_tasks_wall_vs_direct"]
            for row in rows
            if row["heldout"][name]["break_even_reuse_tasks_wall_vs_direct"] is not None
        ]
        summaries[name] = {
            "mean_exact_rate": float(np.mean(per_seed)),
            "seed_cluster_95_ci": _ci(per_seed, 20261700 + len(name)),
            "per_seed_exact_rate": per_seed,
            "mean_end_to_end_wall_ms_per_heldout_task": float(np.mean([
                row["heldout"][name]["end_to_end_wall_ms_per_heldout_task"] for row in rows
            ])),
            "mean_end_to_end_cpu_ms_per_heldout_task": float(np.mean([
                row["heldout"][name]["end_to_end_cpu_ms_per_heldout_task"] for row in rows
            ])),
            "mean_selection_wall_ms_per_seed": float(np.mean([
                row["heldout"][name]["selection_wall_ms"] for row in rows
            ])),
            "mean_selection_cpu_ms_per_seed": float(np.mean([
                row["heldout"][name]["selection_cpu_ms"] for row in rows
            ])),
            "mean_search_nodes_per_heldout_task": float(np.mean([
                row["heldout"][name]["search_nodes"] / len(held_pairs) for row in rows
            ])),
            "mean_end_to_end_wall_saving_vs_direct": float(np.mean(wall_saving)),
            "seed_cluster_wall_saving_95_ci": _ci(wall_saving, 20261800 + len(name)),
            "mean_end_to_end_cpu_saving_vs_direct": float(np.mean(cpu_saving)),
            "seed_cluster_cpu_saving_95_ci": _ci(cpu_saving, 20261900 + len(name)),
            "median_break_even_reuse_tasks_wall": (
                float(np.median(break_even_wall)) if break_even_wall else None
            ),
            "seeds_with_finite_wall_break_even": len(break_even_wall),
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
            "policy_execution_order": "randomized independently per held-out task with deterministic seed",
            "end_to_end_scope": "selection/discovery plus held-out synthesis and verification; shared task construction and demonstration generation are excluded and disclosed",
            "included_costs": ["candidate discovery", "macro selection", "held-out synthesis", "held-out verification"],
            "excluded_costs": ["task generation", "demonstration generation", "process startup", "environment setup", "external oracle/network", "library serialization and maintenance"],
            "break_even_definition": "ceil(selection setup cost / per-task inference saving); null if reuse inference is not faster than direct baseline",
            "timing_note": "Wall and process CPU are measured externally around full calls; method order is randomized per task. This is a synthetic bounded-DSL diagnostic, not a G5 gate claim.",
            "frozen_track2_threshold_changed": False,
        },
        "summaries": summaries,
        "per_seed": rows,
        "scope_warning": "Synthetic supplied nine-operator DSL only; pair lookahead tests greedy stopping behavior, not open-world primitive invention. End-to-end timing excludes the explicitly listed shared and deployment costs.",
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
