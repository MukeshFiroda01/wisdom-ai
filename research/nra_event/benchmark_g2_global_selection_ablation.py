"""Exploratory G2 ablation of phrase-greedy versus global compression selection.

The frozen 30-seed G2 result is unchanged. This ablation reuses the exact-fit
candidate sets and compares the existing phrase-ranked selector with the
existing global compression-cost coordinate-descent selector.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean
from time import perf_counter

import numpy as np

from research.nra_event.benchmark_g2_unseen_compositions import (
    HELDOUT_PROGRAMS,
    MOTIFS,
    TRAIN_PROGRAMS,
    _examples,
)
from research.nra_event.program_candidate_induction import (
    discover_joint_library,
    select_candidates_by_global_compression_cost,
)
from research.nra_event.program_induction import synthesize
from research.nra_event.program_library import learn_library
from research.nra_event.program_library_synthesis import synthesize_with_library

DEFAULT_SEEDS = tuple(range(20270101, 20270106))
GLOBAL_PRIMITIVE_BUDGETS = (8, 16, 34)


def _mean_ci(values, seed, replicates):
    array = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(array), size=(replicates, len(array)))
    means = array[indices].mean(axis=1)
    low, high = np.quantile(means, [0.025, 0.975])
    return [float(low), float(high)]


def run_seed(seed, train_examples=6, max_sweeps=2):
    training_sets = []
    for index, program in enumerate(TRAIN_PROGRAMS):
        examples, _ = _examples(
            program, seed * 1009 + index, train_examples, 8
        )
        training_sets.append(examples)

    discovery = discover_joint_library(
        training_sets,
        max_depth=3,
        max_phrase_length=2,
        max_shared_phrases=len(MOTIFS),
        min_task_support=3,
    )
    phrase_library = discovery["library"]
    global_by_budget = {}
    for budget in GLOBAL_PRIMITIVE_BUDGETS:
        global_started = perf_counter()
        chosen, selected_phrases, evaluations = select_candidates_by_global_compression_cost(
            discovery["candidate_sets"],
            max_phrase_length=2,
            min_task_support=3,
            max_sweeps=max_sweeps,
            max_primitives=budget,
        )
        selection_elapsed_ms = (perf_counter() - global_started) * 1000
        library_started = perf_counter()
        learned = learn_library(
            chosen,
            min_frequency=3,
            max_primitive_length=2,
            max_primitives=budget,
        )
        library_build_elapsed_ms = (perf_counter() - library_started) * 1000
        global_by_budget[budget] = {
            "chosen": chosen,
            "phrases": selected_phrases,
            "library": learned.library,
            "selection_elapsed_ms": selection_elapsed_ms,
            "library_build_elapsed_ms": library_build_elapsed_ms,
            "elapsed_ms": selection_elapsed_ms + library_build_elapsed_ms,
            "candidate_evaluations": evaluations,
        }

    phrase_prefix_selected = 0
    global_prefix_selected = {budget: 0 for budget in GLOBAL_PRIMITIVE_BUDGETS}
    global_exact_selected = {budget: 0 for budget in GLOBAL_PRIMITIVE_BUDGETS}
    phrase_exact_selected = 0
    exact_program_candidate_present = 0
    true_motif_candidate_present = 0
    for index, true_program in enumerate(TRAIN_PROGRAMS):
        candidates = discovery["candidate_sets"][index]
        phrase_choice = discovery["chosen_programs"][index]
        exact_program_candidate_present += int(true_program in candidates)
        true_motif_candidate_present += int(any(
            tuple(candidate[:2]) == tuple(true_program[:2])
            for candidate in candidates
        ))
        phrase_prefix_selected += int(tuple(phrase_choice[:2]) == tuple(true_program[:2]))
        phrase_exact_selected += int(tuple(phrase_choice) == tuple(true_program))
        for budget, result in global_by_budget.items():
            global_prefix_selected[budget] += int(
                tuple(result["chosen"][index][:2]) == tuple(true_program[:2])
            )
            global_exact_selected[budget] += int(
                tuple(result["chosen"][index]) == tuple(true_program)
            )

    counts = {
        "bfs": {"solved": 0, "exact": 0, "nodes": []},
        "phrase": {"solved": 0, "exact": 0, "nodes": []},
        **{
            f"global_{budget}": {"solved": 0, "exact": 0, "nodes": []}
            for budget in GLOBAL_PRIMITIVE_BUDGETS
        },
    }
    for index, program in enumerate(HELDOUT_PROGRAMS):
        examples, heldout = _examples(
            program, seed * 1000003 + 50000 + index, train_examples, 8
        )
        baseline = synthesize(examples, max_depth=3)
        phrase = synthesize_with_library(examples, phrase_library, max_depth=2)
        results = [
            ("bfs", baseline, None),
            ("phrase", phrase, phrase_library),
        ]
        results.extend(
            (
                f"global_{budget}",
                synthesize_with_library(examples, result["library"], max_depth=2),
                result["library"],
            )
            for budget, result in global_by_budget.items()
        )
        for name, result, library in results:
            counts[name]["nodes"].append(result.programs_examined)
            if result.program is not None:
                counts[name]["solved"] += 1
                if all(
                    (result.apply(x) if library is None else result.apply(x, library)) == y
                    for x, y in heldout
                ):
                    counts[name]["exact"] += 1

    return {
        "seed": seed,
        "training_tasks": len(TRAIN_PROGRAMS),
        "heldout_programs": len(HELDOUT_PROGRAMS),
        "train_examples_per_task": train_examples,
        "max_sweeps": max_sweeps,
        "candidate_sets_examined": discovery["candidates_examined_total"],
        "mean_candidates_per_training_task": mean(
            len(candidates) for candidates in discovery["candidate_sets"]
        ),
        "phrase_discovery_elapsed_ms": discovery["enumeration_elapsed_ms"],
        "exact_true_program_candidate_rate": exact_program_candidate_present / len(TRAIN_PROGRAMS),
        "true_motif_candidate_rate": true_motif_candidate_present / len(TRAIN_PROGRAMS),
        "phrase_selector_true_motif_rate": phrase_prefix_selected / len(TRAIN_PROGRAMS),
        "phrase_selector_exact_program_rate": phrase_exact_selected / len(TRAIN_PROGRAMS),
        "global_selection_by_budget": {
            str(budget): {
                "true_motif_selection_rate": global_prefix_selected[budget] / len(TRAIN_PROGRAMS),
                "exact_program_selection_rate": global_exact_selected[budget] / len(TRAIN_PROGRAMS),
                "selection_elapsed_ms": result["selection_elapsed_ms"],
                "library_build_elapsed_ms": result["library_build_elapsed_ms"],
                "elapsed_ms": result["elapsed_ms"],
                "global_total_elapsed_ms": (
                    discovery["enumeration_elapsed_ms"] + result["elapsed_ms"]
                ),
                "candidate_evaluations": result["candidate_evaluations"],
                "library_size": len(result["library"]),
                "library_definition_tokens": sum(len(v) + 1 for v in result["library"].values()),
            }
            for budget, result in global_by_budget.items()
        },
        "phrase_library_size": len(phrase_library),
        "phrase_library_definition_tokens": sum(len(v) + 1 for v in phrase_library.values()),
        "heldout": {
            name: {
                "solved": row["solved"],
                "exact": row["exact"],
                "exact_rate": row["exact"] / len(HELDOUT_PROGRAMS),
                "mean_search_nodes": mean(row["nodes"]),
            }
            for name, row in counts.items()
        },
    }


def summarize(rows, bootstrap_replicates=5000):
    if not rows:
        raise ValueError("at least one seed result is required")
    summary = {}
    names = ("bfs", "phrase", *(f"global_{budget}" for budget in GLOBAL_PRIMITIVE_BUDGETS))
    for name in names:
        rates = [row["heldout"][name]["exact_rate"] for row in rows]
        nodes = [row["heldout"][name]["mean_search_nodes"] for row in rows]
        summary[name] = {
            "mean_exact_rate": float(np.mean(rates)),
            "seed_bootstrap_95_ci": _mean_ci(rates, 20261230 + len(name), bootstrap_replicates),
            "mean_search_nodes": float(np.mean(nodes)),
        }
    for metric in (
        "exact_true_program_candidate_rate",
        "true_motif_candidate_rate",
        "phrase_selector_true_motif_rate",
        "phrase_selector_exact_program_rate",
        "phrase_discovery_elapsed_ms",
        "phrase_library_size",
    ):
        summary[metric] = float(np.mean([row[metric] for row in rows]))
    summary["global_selection_by_budget"] = {}
    for budget in GLOBAL_PRIMITIVE_BUDGETS:
        per_seed = [row["global_selection_by_budget"][str(budget)] for row in rows]
        summary["global_selection_by_budget"][str(budget)] = {
            **{
                key: {
                    "mean": float(np.mean([row[key] for row in per_seed])),
                    "seed_bootstrap_95_ci": _mean_ci(
                        [row[key] for row in per_seed], 20261230 + budget + len(key), bootstrap_replicates
                    ),
                }
                for key in ("true_motif_selection_rate", "exact_program_selection_rate")
            },
            **{
                key: float(np.mean([row[key] for row in per_seed]))
                for key in ("selection_elapsed_ms", "library_build_elapsed_ms", "elapsed_ms", "global_total_elapsed_ms", "candidate_evaluations", "library_size", "library_definition_tokens")
            }
        }
    return summary


def run(seeds=DEFAULT_SEEDS, train_examples=6, max_sweeps=2, bootstrap_replicates=5000):
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        raise ValueError("at least two unique seeds are required")
    if train_examples != 6:
        raise ValueError("exploratory selector ablation is locked to six demonstrations")
    if max_sweeps < 1 or bootstrap_replicates < 1000:
        raise ValueError("max_sweeps >=1 and bootstrap_replicates >=1000 required")
    rows = [run_seed(seed, train_examples, max_sweeps) for seed in seeds]
    return {
        "protocol": {
            "purpose": "exploratory selector ablation; does not replace frozen G2 primary audit",
            "seeds": list(seeds),
            "training_programs_per_seed": len(TRAIN_PROGRAMS),
            "heldout_programs_per_seed": len(HELDOUT_PROGRAMS),
            "train_examples_per_task": train_examples,
            "heldout_examples_per_task": 8,
            "dsl_operator_count": 9,
            "baseline": "conventional BFS to depth 3",
            "phrase_selector": "cross-task phrase-support greedy selection",
            "global_selector": "global compression-cost coordinate descent over the same exact-fit candidate sets",
            "global_primitive_budgets": list(GLOBAL_PRIMITIVE_BUDGETS),
            "global_selection_max_sweeps": max_sweeps,
            "bootstrap_unit": "independent seed",
            "bootstrap_replicates": bootstrap_replicates,
            "scope": "known DSL, synthetic list transformations; no unknown primitive invention",
        },
        "summary": summarize(rows, bootstrap_replicates),
        "per_seed": rows,
        "interpretation": (
            "This ablation tests whether the existing global description-length selector "
            "at several primitive budgets can improve over the phrase-ranked selector. All selectors receive the same "
            "exact-fit candidate sets; no held-out data or hidden task labels are used."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--train-examples", type=int, default=6)
    parser.add_argument("--max-sweeps", type=int, default=2)
    parser.add_argument("--bootstrap-replicates", type=int, default=5000)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = run(args.seeds, args.train_examples, args.max_sweeps, args.bootstrap_replicates)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
