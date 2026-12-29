"""Strict G2 diagnostic holding out entire ordered operator-pair motifs.

Unlike the continuation holdout, no ordered two-operator motif in the test
set appears in training. The primitive DSL remains supplied to both methods.
This is still a bounded synthetic DSL benchmark, not open-world discovery.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean

import numpy as np

from research.nra_event.program_candidate_induction import discover_joint_library
from research.nra_event.program_induction import OPERATORS, execute, synthesize
from research.nra_event.program_library_synthesis import synthesize_with_library
from research.nra_event.benchmark_g2_unseen_compositions import _examples

OP_NAMES = tuple(OPERATORS)
ALL_MOTIFS = tuple((left, right) for left in OP_NAMES for right in OP_NAMES if left != right)
HELDOUT_MOTIFS = tuple(motif for i, motif in enumerate(ALL_MOTIFS) if i % 3 == 0)
TRAIN_MOTIFS = tuple(motif for i, motif in enumerate(ALL_MOTIFS) if i % 3 != 0)
TRAIN_PROGRAMS = tuple(motif + (tail,) for motif in TRAIN_MOTIFS for tail in OP_NAMES)
HELDOUT_PROGRAMS = tuple(motif + (tail,) for motif in HELDOUT_MOTIFS for tail in OP_NAMES)


def run_seed(seed: int, train_examples: int = 6, heldout_examples: int = 8) -> dict:
    training_sets = []
    for index, program in enumerate(TRAIN_PROGRAMS):
        examples, _ = _examples(program, seed * 1009 + index, train_examples, heldout_examples)
        training_sets.append(examples)

    discovery = discover_joint_library(
        training_sets,
        max_depth=3,
        max_phrase_length=2,
        max_shared_phrases=len(ALL_MOTIFS),
        min_task_support=3,
    )
    library = discovery["library"]
    baseline_exact = library_exact = baseline_solved = library_solved = 0
    baseline_details, library_details = [], []
    baseline_nodes, library_nodes = [], []

    for index, program in enumerate(HELDOUT_PROGRAMS):
        examples, heldout = _examples(
            program, seed * 1000003 + 70000 + index, train_examples, heldout_examples
        )
        baseline = synthesize(examples, max_depth=3)
        baseline_nodes.append(baseline.programs_examined)
        base_solved = baseline.program is not None
        base_exact = base_solved and all(baseline.apply(x) == y for x, y in heldout)
        baseline_solved += int(base_solved)
        baseline_exact += int(base_exact)
        baseline_details.append(bool(base_exact))

        candidate = synthesize_with_library(examples, library, max_depth=2)
        library_nodes.append(candidate.programs_examined)
        lib_solved = candidate.program is not None
        lib_exact = lib_solved and all(candidate.apply(x, library) == y for x, y in heldout)
        library_solved += int(lib_solved)
        library_exact += int(lib_exact)
        library_details.append(bool(lib_exact))

    return {
        "seed": seed,
        "training_motif_count": len(TRAIN_MOTIFS),
        "heldout_motif_count": len(HELDOUT_MOTIFS),
        "training_program_count": len(TRAIN_PROGRAMS),
        "heldout_program_count": len(HELDOUT_PROGRAMS),
        "learned_library": {name: list(body) for name, body in library.items()},
        "learned_macro_count": len(library),
        "candidate_sets_examined": discovery["candidates_examined_total"],
        "library_discovery_elapsed_ms": discovery["enumeration_elapsed_ms"],
        "baseline": {
            "solved": baseline_solved,
            "exact": baseline_exact,
            "exact_rate": baseline_exact / len(HELDOUT_PROGRAMS),
            "mean_search_nodes": mean(baseline_nodes),
            "per_task_exact": baseline_details,
        },
        "shared_library": {
            "solved": library_solved,
            "exact": library_exact,
            "exact_rate": library_exact / len(HELDOUT_PROGRAMS),
            "mean_search_nodes": mean(library_nodes),
            "per_task_exact": library_details,
        },
    }


def run_many(seeds, train_examples=6, heldout_examples=8, bootstrap_replicates=10000):
    if len(seeds) < 5 or len(set(seeds)) != len(seeds):
        raise ValueError("at least five unique seeds required")
    if bootstrap_replicates < 1000:
        raise ValueError("at least 1000 bootstrap replicates required")
    rows = [run_seed(seed, train_examples, heldout_examples) for seed in seeds]
    baseline = np.asarray([r["baseline"]["exact_rate"] for r in rows])
    library = np.asarray([r["shared_library"]["exact_rate"] for r in rows])
    rng = np.random.default_rng(20261229)
    idx = rng.integers(0, len(rows), size=(bootstrap_replicates, len(rows)))
    def ci(values):
        return [float(v) for v in np.quantile(values, [0.025, 0.975])]
    return {
        "protocol": {
            "seeds": list(seeds),
            "seed_count": len(seeds),
            "training_motifs": [list(m) for m in TRAIN_MOTIFS],
            "heldout_motifs": [list(m) for m in HELDOUT_MOTIFS],
            "training_motif_count": len(TRAIN_MOTIFS),
            "heldout_motif_count": len(HELDOUT_MOTIFS),
            "training_programs_per_seed": len(TRAIN_PROGRAMS),
            "heldout_programs_per_seed": len(HELDOUT_PROGRAMS),
            "heldout_task_seed_units": len(HELDOUT_PROGRAMS) * len(seeds),
            "motif_overlap": len(set(TRAIN_MOTIFS) & set(HELDOUT_MOTIFS)),
            "dsl_operator_count": len(OP_NAMES),
            "primitive_semantics": "supplied identically to both methods",
            "baseline": "conventional breadth-first enumerative synthesis, depth 3",
            "library_method": "training-only joint macro discovery then synthesis to depth 2",
            "selection_uses_heldout": False,
            "acceptance_floor": 0.95,
            "bootstrap_unit": "independent seed",
            "bootstrap_replicates": bootstrap_replicates,
        },
        "summary": {
            "baseline_mean_exact_rate": float(baseline.mean()),
            "baseline_seed_cluster_95_ci": ci(baseline[idx].mean(axis=1)),
            "shared_library_mean_exact_rate": float(library.mean()),
            "shared_library_seed_cluster_95_ci": ci(library[idx].mean(axis=1)),
            "shared_library_minus_baseline": float((library-baseline).mean()),
            "paired_delta_seed_cluster_95_ci": ci((library-baseline)[idx].mean(axis=1)),
            "seeds_at_or_above_95_percent": int(np.sum(library >= 0.95)),
        },
        "per_seed": rows,
        "scope_warning": "A stricter within-DSL compositional generalisation test; not evidence of primitive invention or open-world synthesis.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, required=True)
    parser.add_argument("--train-examples", type=int, default=6)
    parser.add_argument("--heldout-examples", type=int, default=8)
    parser.add_argument("--bootstrap-replicates", type=int, default=10000)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run_many(args.seeds, args.train_examples, args.heldout_examples, args.bootstrap_replicates)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], indent=2))
