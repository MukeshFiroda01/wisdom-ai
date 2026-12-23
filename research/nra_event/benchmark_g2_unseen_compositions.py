"""G2 held-out program-composition audit with a conventional BFS baseline.

The 204 held-out programs are distinct three-operator compositions. Each
composition family shares a two-operator motif, learned only from separate
training compositions. The DSL vocabulary is supplied to both methods.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from statistics import mean

import numpy as np

from research.nra_event.program_candidate_induction import discover_joint_library
from research.nra_event.program_induction import OPERATORS, execute, synthesize
from research.nra_event.program_library_synthesis import synthesize_with_library

OP_NAMES = tuple(OPERATORS)
MOTIFS = tuple((left, right) for left in OP_NAMES for right in OP_NAMES if left != right)[:34]
def _training_tails(motif_index: int):
    start = motif_index % len(OP_NAMES)
    return tuple(OP_NAMES[(start + offset) % len(OP_NAMES)] for offset in range(3))


TRAIN_PROGRAMS = tuple(
    motif + (tail,)
    for index, motif in enumerate(MOTIFS)
    for tail in _training_tails(index)
)
HELDOUT_PROGRAMS = tuple(
    motif + (tail,)
    for index, motif in enumerate(MOTIFS)
    for tail in OP_NAMES
    if tail not in _training_tails(index)
)


def _examples(program, seed: int, train_count: int = 6, heldout_count: int = 8):
    rng = random.Random(seed)
    inputs = []
    while len(inputs) < train_count + heldout_count:
        candidate = tuple(rng.randint(-11, 11) for _ in range(rng.randint(4, 8)))
        if candidate not in inputs:
            inputs.append(candidate)
    training = [(x, execute(program, x)) for x in inputs[:train_count]]
    heldout = [(x, execute(program, x)) for x in inputs[train_count:]]
    return training, heldout


def _evaluate_candidate(result, library, heldout):
    if result.program is None:
        return False
    return all(result.apply(x, library) == y for x, y in heldout)


def run_seed(seed: int, train_examples: int = 6, heldout_examples: int = 8):
    training_sets = []
    training_search_nodes = 0
    for index, program in enumerate(TRAIN_PROGRAMS):
        examples, _ = _examples(program, seed * 1009 + index, train_examples, heldout_examples)
        training_sets.append(examples)

    discovery = discover_joint_library(
        training_sets,
        max_depth=3,
        max_phrase_length=2,
        max_shared_phrases=len(MOTIFS),
        min_task_support=3,
    )
    library = discovery["library"]
    training_candidate_sizes = [
        len(candidates) for candidates in discovery["candidate_sets"]
    ]
    exact_true_program_candidates = 0
    true_motif_prefix_candidates = 0
    true_motif_prefix_selected = 0
    exact_true_program_selected = 0
    for task_index, true_program in enumerate(TRAIN_PROGRAMS):
        candidates = discovery["candidate_sets"][task_index]
        chosen_program = discovery["chosen_programs"][task_index]
        if true_program in candidates:
            exact_true_program_candidates += 1
        if any(tuple(candidate[:2]) == tuple(true_program[:2]) for candidate in candidates):
            true_motif_prefix_candidates += 1
        if tuple(chosen_program[:2]) == tuple(true_program[:2]):
            true_motif_prefix_selected += 1
        if tuple(chosen_program) == tuple(true_program):
            exact_true_program_selected += 1
    if len(library) < len(MOTIFS):
        # Keep the result honest; the benchmark still runs, but reports the
        # number of learned motifs rather than assuming complete library recovery.
        pass

    baseline_solved = baseline_exact = library_solved = library_exact = 0
    baseline_nodes = []
    library_nodes = []
    baseline_details = []
    library_details = []
    for index, program in enumerate(HELDOUT_PROGRAMS):
        examples, heldout = _examples(
            program, seed * 1000003 + 50000 + index, train_examples, heldout_examples
        )
        baseline = synthesize(examples, max_depth=3)
        baseline_nodes.append(baseline.programs_examined)
        if baseline.program is not None:
            baseline_solved += 1
            exact = all(baseline.apply(x) == y for x, y in heldout)
            baseline_exact += int(exact)
        else:
            exact = False
        baseline_details.append(exact)

        candidate = synthesize_with_library(examples, library, max_depth=2)
        library_nodes.append(candidate.programs_examined)
        if candidate.program is not None:
            library_solved += 1
            exact_library = _evaluate_candidate(candidate, library, heldout)
            library_exact += int(exact_library)
        else:
            exact_library = False
        library_details.append(exact_library)

    return {
        "seed": seed,
        "training_programs": len(TRAIN_PROGRAMS),
        "heldout_unique_programs": len(HELDOUT_PROGRAMS),
        "training_examples_per_program": train_examples,
        "heldout_examples_per_program": heldout_examples,
        "learned_library": {name: list(body) for name, body in library.items()},
        "learned_motif_count": len(library),
        "library_definition_operator_tokens": sum(len(body) + 1 for body in library.values()),
        "candidate_sets_examined": discovery["candidates_examined_total"],
        "library_discovery_elapsed_ms": discovery["enumeration_elapsed_ms"],
        "training_identifiability": {
            "training_tasks": len(TRAIN_PROGRAMS),
            "exact_true_program_present_in_candidate_set": exact_true_program_candidates,
            "true_motif_prefix_present_in_candidate_set": true_motif_prefix_candidates,
            "true_motif_prefix_selected": true_motif_prefix_selected,
            "exact_true_program_selected": exact_true_program_selected,
            "mean_exact_fit_candidates_per_training_task": mean(training_candidate_sizes),
        },
        "baseline": {
            "solved": baseline_solved,
            "exact_heldout": baseline_exact,
            "exact_rate": baseline_exact / len(HELDOUT_PROGRAMS),
            "mean_search_nodes": mean(baseline_nodes),
            "per_task_exact": baseline_details,
        },
        "shared_library": {
            "solved": library_solved,
            "exact_heldout": library_exact,
            "exact_rate": library_exact / len(HELDOUT_PROGRAMS),
            "mean_search_nodes": mean(library_nodes),
            "per_task_exact": library_details,
        },
        "scope_warning": (
            "Supplied nine-operator DSL; held-out programs are unseen three-operator "
            "compositions, but all are generated from a predeclared two-operator motif "
            "family. This does not test invention of unknown primitive semantics."
        ),
    }


def run_many(seeds, train_examples=6, heldout_examples=8, bootstrap_replicates=10000):
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        raise ValueError("at least two unique seeds are required")
    if bootstrap_replicates < 1000:
        raise ValueError("at least 1000 bootstrap replicates are required")
    rows = [run_seed(seed, train_examples, heldout_examples) for seed in seeds]
    baseline = np.asarray([row["baseline"]["exact_rate"] for row in rows], dtype=float)
    library = np.asarray([row["shared_library"]["exact_rate"] for row in rows], dtype=float)
    rng = np.random.default_rng(20261223)
    indices = rng.integers(0, len(rows), size=(bootstrap_replicates, len(rows)))
    base_draws = baseline[indices].mean(axis=1)
    lib_draws = library[indices].mean(axis=1)
    delta_draws = (library - baseline)[indices].mean(axis=1)
    def ci(values):
        low, high = np.quantile(values, [0.025, 0.975])
        return [float(low), float(high)]
    return {
        "protocol": {
            "seeds": list(seeds),
            "independent_seed_count": len(seeds),
            "unique_heldout_programs_per_seed": len(HELDOUT_PROGRAMS),
            "heldout_task_seed_units": len(HELDOUT_PROGRAMS) * len(seeds),
            "unique_heldout_programs_across_protocol": len(HELDOUT_PROGRAMS),
            "training_programs_per_seed": len(TRAIN_PROGRAMS),
            "training_examples_per_program": train_examples,
            "heldout_examples_per_program": heldout_examples,
            "dsl_operator_count": len(OP_NAMES),
            "heldout_program_depth": 3,
            "library_search_depth": 2,
            "baseline": "conventional breadth-first enumerative synthesis, max depth 3",
            "library_method": "multi-task exact-fit candidate selection, learned motif library, then synthesis to depth 2",
            "acceptance_floor": 0.95,
            "bootstrap_unit": "independent seed",
            "bootstrap_replicates": bootstrap_replicates,
        },
        "summary": {
            "baseline_mean_exact_rate": float(baseline.mean()),
            "baseline_seed_bootstrap_95_ci": ci(base_draws),
            "shared_library_mean_exact_rate": float(library.mean()),
            "shared_library_seed_bootstrap_95_ci": ci(lib_draws),
            "shared_library_minus_baseline_mean": float((library-baseline).mean()),
            "paired_seed_bootstrap_delta_95_ci": ci(delta_draws),
            "shared_library_seeds_at_or_above_95_percent": int(np.sum(library >= 0.95)),
            "median_learned_motif_count": float(np.median([row["learned_motif_count"] for row in rows])),
        },
        "per_seed": rows,
        "interpretation": (
            "A G2 pass requires the shared-library method to reach at least 95% "
            "exact generalization across the 204 held-out programs per seed, with "
            "the seed-level confidence interval and baseline comparison inspected. "
            "Passing this bounded DSL benchmark is not evidence of open-world program synthesis."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, required=True)
    parser.add_argument("--train-examples", type=int, default=6)
    parser.add_argument("--heldout-examples", type=int, default=8)
    parser.add_argument("--bootstrap-replicates", type=int, default=10000)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run_many(args.seeds, args.train_examples, args.heldout_examples, args.bootstrap_replicates)
    rendered = json.dumps(result, indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
