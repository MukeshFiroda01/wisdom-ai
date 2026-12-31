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
from itertools import product

import numpy as np

from research.nra_event.program_candidate_induction import discover_joint_library
from research.nra_event.program_induction import OPERATORS, execute, synthesize
from research.nra_event.program_library_synthesis import synthesize_with_library
from research.nra_event.program_library import expand_program
from research.nra_event.benchmark_g2_unseen_compositions import _examples

OP_NAMES = tuple(OPERATORS)
ALL_MOTIFS = tuple((left, right) for left in OP_NAMES for right in OP_NAMES if left != right)
MOTIF_SIGNATURE_INPUTS = tuple(
    values
    for length in range(4)
    for values in product((-2, -1, 0, 1, 2), repeat=length)
)
_signature_groups = {}
for _motif in ALL_MOTIFS:
    _signature = tuple(execute(_motif, values) for values in MOTIF_SIGNATURE_INPUTS)
    _signature_groups.setdefault(_signature, []).append(_motif)
MOTIF_EQUIVALENCE_CLASSES = tuple(
    tuple(sorted(group))
    for group in sorted(_signature_groups.values(), key=lambda group: min(group))
)
PAIR_MOTIF_CLASSES = tuple(group for group in MOTIF_EQUIVALENCE_CLASSES if len(group) == 2)
# Hold out whole two-member behavioral classes. This yields 26 motifs / 234
# held-out compositions, while ensuring no held-out motif shares its complete
# finite-domain signature with any training motif.
HELDOUT_MOTIF_CLASSES = tuple(
    group for index, group in enumerate(PAIR_MOTIF_CLASSES) if index % 2 == 1
)
HELDOUT_MOTIFS = tuple(motif for group in HELDOUT_MOTIF_CLASSES for motif in group)
TRAIN_MOTIFS = tuple(motif for motif in ALL_MOTIFS if motif not in set(HELDOUT_MOTIFS))
TRAIN_MOTIF_CLASSES = tuple(
    group for group in MOTIF_EQUIVALENCE_CLASSES if group not in HELDOUT_MOTIF_CLASSES
)
TRAIN_PROGRAMS = tuple(motif + (tail,) for motif in TRAIN_MOTIFS for tail in OP_NAMES)
HELDOUT_PROGRAMS = tuple(motif + (tail,) for motif in HELDOUT_MOTIFS for tail in OP_NAMES)


def _structurally_representable(program: tuple[str, ...], library: dict, max_depth: int = 2) -> bool:
    """Whether the learned vocabulary can express the exact target token sequence.

    This is a diagnostic against the known synthetic target, not a learner
    decision: it measures vocabulary coverage separately from fitting/ranking.
    """
    names = tuple(OPERATORS) + tuple(sorted(library))
    for depth in range(max_depth + 1):
        for candidate in product(names, repeat=depth):
            if expand_program(candidate, library) == program:
                return True
    return False


def run_seed(seed: int, train_examples: int = 6, heldout_examples: int = 8, validation_examples: int = 2) -> dict:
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
        allow_nested_primitives=False,
        candidate_selector="phrase_support",
    )
    library = discovery["library"]
    baseline_exact = library_exact = baseline_solved = library_solved = 0
    hybrid_exact = hybrid_solved = hybrid_fallbacks = 0
    validated_baseline_exact = validated_library_exact = validated_hybrid_exact = 0
    validated_baseline_solved = validated_library_solved = validated_hybrid_solved = 0
    validation_rejected_original_candidates = 0
    validated_baseline_nodes, validated_library_nodes = [], []
    baseline_details, library_details, hybrid_details = [], [], []
    library_solved_details = []
    structurally_representable = []
    baseline_nodes, library_nodes, hybrid_nodes = [], [], []

    for index, program in enumerate(HELDOUT_PROGRAMS):
        structurally_representable.append(_structurally_representable(program, library, max_depth=2))
        examples, heldout = _examples(
            program, seed * 1000003 + 70000 + index, train_examples, heldout_examples
        )
        baseline = synthesize(examples, max_depth=3)
        base_solved = baseline.program is not None
        base_exact = base_solved and all(baseline.apply(x) == y for x, y in heldout)
        baseline_nodes.append(baseline.programs_examined)
        baseline_solved += int(base_solved)
        baseline_exact += int(base_exact)
        baseline_details.append(bool(base_exact))

        candidate = synthesize_with_library(examples, library, max_depth=2)
        # Independent validation demonstrations use a separate RNG stream.
        # They are disjoint from synthesis and untouched test examples and
        # are not used for shared-library discovery.
        validation, _ = _examples(
            program, seed * 1000033 + 90000 + index, validation_examples, 0
        )
        training_inputs = {tuple(x) for x, _ in examples}
        validation_inputs = {tuple(x) for x, _ in validation}
        heldout_inputs = {tuple(x) for x, _ in heldout}
        if (training_inputs & validation_inputs) or (training_inputs & heldout_inputs) or (validation_inputs & heldout_inputs):
            raise AssertionError("G2 train/validation/test input overlap")
        original_candidate_validated = (
            candidate.program is not None
            and all(candidate.apply(x, library) == y for x, y in validation)
        )
        if candidate.program is not None and not original_candidate_validated:
            validation_rejected_original_candidates += 1

        augmented_examples = tuple(examples) + tuple(validation)
        validated_baseline = synthesize(augmented_examples, max_depth=3)
        validated_baseline_nodes.append(validated_baseline.programs_examined)
        validated_baseline_solved += int(validated_baseline.program is not None)
        validated_baseline_is_exact = (
            validated_baseline.program is not None
            and all(validated_baseline.apply(x) == y for x, y in heldout)
        )
        validated_baseline_exact += int(validated_baseline_is_exact)

        validated_candidate = synthesize_with_library(augmented_examples, library, max_depth=2)
        validated_library_nodes.append(validated_candidate.programs_examined)
        validated_library_solved += int(validated_candidate.program is not None)
        validated_library_is_exact = (
            validated_candidate.program is not None
            and all(validated_candidate.apply(x, library) == y for x, y in heldout)
        )
        validated_library_exact += int(validated_library_is_exact)
        if validated_candidate.program is not None:
            validated_hybrid_solved += 1
            validated_hybrid_exact += int(validated_library_is_exact)
        else:
            validated_hybrid_solved += int(validated_baseline.program is not None)
            validated_hybrid_exact += int(validated_baseline_is_exact)

        lib_solved = candidate.program is not None
        lib_exact = lib_solved and all(candidate.apply(x, library) == y for x, y in heldout)
        library_nodes.append(candidate.programs_examined)
        library_solved += int(lib_solved)
        library_solved_details.append(bool(lib_solved))
        library_exact += int(lib_exact)
        library_details.append(bool(lib_exact))

        # Predeclared hybrid policy: use the macro-bounded synthesis result if
        # it finds a training-consistent candidate; otherwise fall back to
        # conventional depth-3 BFS. The fallback decision uses training fit
        # only, never held-out labels.
        if lib_solved:
            hybrid_solved += 1
            hybrid_exact += int(lib_exact)
            hybrid_details.append(bool(lib_exact))
            hybrid_nodes.append(candidate.programs_examined)
        else:
            hybrid_fallbacks += 1
            hybrid_solved += int(base_solved)
            hybrid_exact += int(base_exact)
            hybrid_details.append(bool(base_exact))
            hybrid_nodes.append(candidate.programs_examined + baseline.programs_examined)

    return {
        "seed": seed,
        "training_motif_count": len(TRAIN_MOTIFS),
        "heldout_motif_count": len(HELDOUT_MOTIFS),
        "training_behavioral_classes": [[list(m) for m in group] for group in TRAIN_MOTIF_CLASSES],
        "heldout_behavioral_classes": [[list(m) for m in group] for group in HELDOUT_MOTIF_CLASSES],
        "training_program_count": len(TRAIN_PROGRAMS),
        "heldout_program_count": len(HELDOUT_PROGRAMS),
        "learned_library": {name: list(body) for name, body in library.items()},
        "learned_macro_count": len(library),
        "library_structural_coverage_count": sum(structurally_representable),
        "library_structural_coverage_rate": mean(structurally_representable),
        "library_structural_coverage_per_task": structurally_representable,
        "candidate_sets_examined": discovery["candidates_examined_total"],
        "library_discovery_elapsed_ms": discovery["enumeration_elapsed_ms"],
        "baseline": {
            "solved": baseline_solved,
            "exact": baseline_exact,
            "exact_rate": baseline_exact / len(HELDOUT_PROGRAMS),
            "mean_search_nodes": mean(baseline_nodes),
            "per_task_exact": baseline_details,
        },
        "shared_library_macro_only": {
            "solved": library_solved,
            "exact": library_exact,
            "exact_rate": library_exact / len(HELDOUT_PROGRAMS),
            "mean_search_nodes": mean(library_nodes),
            "per_task_exact": library_details,
            "per_task_solved": library_solved_details,
        },
        "validation_augmented_equal_supervision": {
            "validation_examples_per_task": validation_examples,
            "validation_rejected_original_macro_candidates": validation_rejected_original_candidates,
            "original_macro_candidate_validation_rejection_rate": (
                validation_rejected_original_candidates / library_solved if library_solved else None
            ),
            "baseline": {
                "solved": validated_baseline_solved,
                "exact": validated_baseline_exact,
                "exact_rate": validated_baseline_exact / len(HELDOUT_PROGRAMS),
                "mean_search_nodes": mean(validated_baseline_nodes),
            },
            "shared_library_macro_only": {
                "solved": validated_library_solved,
                "exact": validated_library_exact,
                "exact_rate": validated_library_exact / len(HELDOUT_PROGRAMS),
                "mean_search_nodes": mean(validated_library_nodes),
            },
            "hybrid_macro_then_bfs_fallback": {
                "solved": validated_hybrid_solved,
                "exact": validated_hybrid_exact,
                "exact_rate": validated_hybrid_exact / len(HELDOUT_PROGRAMS),
                "fallback_tasks": len(HELDOUT_PROGRAMS) - validated_library_solved,
            },
        },
        "hybrid_macro_then_bfs_fallback": {
            "solved": hybrid_solved,
            "exact": hybrid_exact,
            "exact_rate": hybrid_exact / len(HELDOUT_PROGRAMS),
            "fallback_tasks": hybrid_fallbacks,
            "fallback_fraction": hybrid_fallbacks / len(HELDOUT_PROGRAMS),
            "mean_measured_search_nodes": mean(hybrid_nodes),
            "per_task_exact": hybrid_details,
            "fallback_rule": "fall back to conventional depth-3 BFS only when macro-bounded search finds no training-consistent candidate; never inspect held-out labels for fallback selection",
        },
    }


def run_many(seeds, train_examples=6, heldout_examples=8, bootstrap_replicates=10000, validation_examples=2):
    if len(seeds) < 5 or len(set(seeds)) != len(seeds):
        raise ValueError("at least five unique seeds required")
    if bootstrap_replicates < 1000:
        raise ValueError("at least 1000 bootstrap replicates required")
    if type(validation_examples) is not int or validation_examples < 1:
        raise ValueError("validation_examples must be a positive integer")
    rows = [run_seed(seed, train_examples, heldout_examples, validation_examples) for seed in seeds]
    baseline = np.asarray([r["baseline"]["exact_rate"] for r in rows])
    library = np.asarray([r["shared_library_macro_only"]["exact_rate"] for r in rows])
    hybrid = np.asarray([r["hybrid_macro_then_bfs_fallback"]["exact_rate"] for r in rows])
    validated_baseline = np.asarray([
        r["validation_augmented_equal_supervision"]["baseline"]["exact_rate"] for r in rows
    ])
    validated_library = np.asarray([
        r["validation_augmented_equal_supervision"]["shared_library_macro_only"]["exact_rate"] for r in rows
    ])
    validated_hybrid = np.asarray([
        r["validation_augmented_equal_supervision"]["hybrid_macro_then_bfs_fallback"]["exact_rate"] for r in rows
    ])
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
            "motif_signature_domain": "all tuples of lengths 0..3 over {-2,-1,0,1,2}",
            "motif_signature_input_count": len(MOTIF_SIGNATURE_INPUTS),
            "motif_equivalence_class_count": len(MOTIF_EQUIVALENCE_CLASSES),
            "training_behavioral_class_count": len(TRAIN_MOTIF_CLASSES),
            "heldout_behavioral_class_count": len(HELDOUT_MOTIF_CLASSES),
            "behavioral_class_overlap": len(set(TRAIN_MOTIF_CLASSES) & set(HELDOUT_MOTIF_CLASSES)),
            "dsl_operator_count": len(OP_NAMES),
            "primitive_semantics": "supplied identically to both methods",
            "baseline": "conventional breadth-first enumerative synthesis, depth 3",
            "library_method": "training-only joint macro discovery with flat non-nested learned macros then synthesis to depth 2; macro-only score reported separately from hybrid fallback",
            "allow_nested_primitives": False,
            "candidate_selector": "phrase_support",
            "hybrid_fallback": "if and only if macro search finds no training-consistent candidate, use conventional BFS depth 3; fallback decision uses training fit only",
            "selection_uses_heldout": False,
            "acceptance_floor": 0.95,
            "validation_examples_per_heldout_task": validation_examples,
            "validation_split": "independent input RNG stream; used only in the separate validation-augmented diagnostic; untouched heldout examples remain the test set",
            "bootstrap_unit": "independent seed",
            "bootstrap_replicates": bootstrap_replicates,
        },
        "summary": {
            "baseline_mean_exact_rate": float(baseline.mean()),
            "baseline_seed_cluster_95_ci": ci(baseline[idx].mean(axis=1)),
            "shared_library_mean_exact_rate": float(library.mean()),
            "shared_library_seed_cluster_95_ci": ci(library[idx].mean(axis=1)),
            "shared_library_minus_baseline": float((library-baseline).mean()),
            "hybrid_fallback_mean_exact_rate": float(hybrid.mean()),
            "hybrid_fallback_seed_cluster_95_ci": ci(hybrid[idx].mean(axis=1)),
            "hybrid_fallback_minus_baseline": float((hybrid-baseline).mean()),
            "hybrid_fallback_paired_delta_seed_cluster_95_ci": ci((hybrid-baseline)[idx].mean(axis=1)),
            "hybrid_fallback_seeds_at_or_above_95_percent": int(np.sum(hybrid >= 0.95)),
            "mean_library_structural_coverage_rate": float(np.mean([row["library_structural_coverage_rate"] for row in rows])),
            "mean_macro_solved_but_structurally_unrepresentable": float(np.mean([
                sum(solved and not representable for solved, representable in zip(
                    row["shared_library_macro_only"]["per_task_solved"],
                    row["library_structural_coverage_per_task"],
                )) / len(HELDOUT_PROGRAMS) for row in rows
            ])),
            "paired_delta_seed_cluster_95_ci": ci((library-baseline)[idx].mean(axis=1)),
            "seeds_at_or_above_95_percent": int(np.sum(library >= 0.95)),
            "validation_augmented_baseline_mean_exact_rate": float(np.mean([
                row["validation_augmented_equal_supervision"]["baseline"]["exact_rate"] for row in rows
            ])),
            "validation_augmented_library_mean_exact_rate": float(np.mean([
                row["validation_augmented_equal_supervision"]["shared_library_macro_only"]["exact_rate"] for row in rows
            ])),
            "validation_augmented_hybrid_mean_exact_rate": float(np.mean([
                row["validation_augmented_equal_supervision"]["hybrid_macro_then_bfs_fallback"]["exact_rate"] for row in rows
            ])),
            "original_macro_candidate_validation_rejection_rate": float(np.sum([
                row["validation_augmented_equal_supervision"]["validation_rejected_original_macro_candidates"] for row in rows
            ]) / max(1, np.sum([row["shared_library_macro_only"]["solved"] for row in rows]))),
            "validation_augmented_baseline_seed_cluster_95_ci": ci(validated_baseline[idx].mean(axis=1)),
            "validation_augmented_library_seed_cluster_95_ci": ci(validated_library[idx].mean(axis=1)),
            "validation_augmented_hybrid_seed_cluster_95_ci": ci(validated_hybrid[idx].mean(axis=1)),
            "validation_augmented_hybrid_minus_baseline": float((validated_hybrid - validated_baseline).mean()),
            "validation_augmented_hybrid_minus_baseline_paired_seed_cluster_95_ci": ci(
                (validated_hybrid - validated_baseline)[idx].mean(axis=1)
            ),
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
    parser.add_argument("--validation-examples", type=int, default=2)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run_many(
        args.seeds, args.train_examples, args.heldout_examples,
        args.bootstrap_replicates, args.validation_examples,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], indent=2))
