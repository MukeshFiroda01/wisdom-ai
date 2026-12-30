"""G2 held-out program-composition audit with a conventional BFS baseline.

The 432 held-out programs cover every ordered pair of distinct operators,
with six unseen third-operator continuations per pair. Each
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
from research.nra_event.program_library import expand_program
from research.nra_event.program_library_synthesis import synthesize_with_library

OP_NAMES = tuple(OPERATORS)
MOTIFS = tuple((left, right) for left in OP_NAMES for right in OP_NAMES if left != right)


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


def _audit_library(library):
    """Score fully expanded macro definitions against known generator motifs."""
    intended = set(MOTIFS)
    expanded = {symbol: expand_program((symbol,), library) for symbol in library}
    recovered = {body for body in expanded.values() if len(body) == 2 and body in intended}
    unintended = [
        {"symbol": symbol, "expanded_body": list(body)}
        for symbol, body in expanded.items()
        if body not in intended
    ]
    return {
        "intended_motif_count": len(intended),
        "exact_motifs_recovered": len(recovered),
        "motif_recall": len(recovered) / len(intended),
        "library_macro_precision": (
            sum(body in intended for body in expanded.values()) / len(expanded) if expanded else 0.0
        ),
        "unintended_macro_bodies": unintended,
        "note": "Post-discovery diagnostic over fully expanded macro definitions; generator labels do not affect discovery or selection.",
    }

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


def run_seed(
    seed: int,
    train_examples: int = 6,
    heldout_examples: int = 8,
    candidate_selector: str = "phrase_support",
):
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
        allow_nested_primitives=False,
        candidate_selector=candidate_selector,
    )
    library = discovery["library"]
    # Generator labels are used only after discovery for diagnostics.
    generator_audit = _audit_library(library)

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
        "candidate_selector": candidate_selector,
        "training_programs": len(TRAIN_PROGRAMS),
        "heldout_unique_programs": len(HELDOUT_PROGRAMS),
        "training_examples_per_program": train_examples,
        "heldout_examples_per_program": heldout_examples,
        "learned_library": {name: list(body) for name, body in library.items()},
        "learned_motif_count": len(library),
        "generator_audit": generator_audit,
        "candidate_count_mean": mean(discovery["candidate_counts_per_task"]),
        "library_definition_operator_tokens": sum(len(body) + 1 for body in library.values()),
        "candidate_sets_examined": discovery["candidates_examined_total"],
        "library_discovery_elapsed_ms": discovery["enumeration_elapsed_ms"],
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


def run_many(
    seeds,
    train_examples=6,
    heldout_examples=8,
    bootstrap_replicates=10000,
    candidate_selector="phrase_support",
):
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        raise ValueError("at least two unique seeds are required")
    if bootstrap_replicates < 1000:
        raise ValueError("at least 1000 bootstrap replicates are required")
    rows = [
        run_seed(seed, train_examples, heldout_examples, candidate_selector)
        for seed in seeds
    ]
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
            "candidate_selector": candidate_selector,
            "independent_seed_count": len(seeds),
            "motif_pair_count": len(MOTIFS),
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
            "mean_generator_motif_recall": float(mean(row["generator_audit"]["motif_recall"] for row in rows)),
            "mean_library_macro_precision": float(mean(row["generator_audit"]["library_macro_precision"] for row in rows)),
        },
        "per_seed": rows,
        "interpretation": (
            "A G2 pass requires the shared-library method to reach at least 95% "
            "exact generalization across the 432 held-out programs per seed, with "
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
    parser.add_argument(
        "--candidate-selector",
        choices=("phrase_support", "global_compression_cost"),
        default="phrase_support",
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run_many(
        args.seeds, args.train_examples, args.heldout_examples,
        args.bootstrap_replicates, args.candidate_selector,
    )
    rendered = json.dumps(result, indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
