"""Evaluate joint candidate-set induction on held-out task compositions."""
from __future__ import annotations

import argparse
import json
from statistics import mean, median
from typing import Sequence

from research.nra_event.benchmark_shared_mechanism_discovery import (
    MOTIFS,
    TAILS,
    _task_examples,
    _task_grid,
)
from research.nra_event.program_candidate_induction import (
    discover_joint_library,
    select_candidates_by_global_compression_cost,
)
from research.nra_event.program_library import learn_library
from research.nra_event.program_induction import synthesize
from research.nra_event.program_library_synthesis import synthesize_with_library


def run(
    *,
    seeds: Sequence[int] = tuple(range(20261217, 20261247)),
    train_examples: int = 6,
) -> dict:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be non-empty and unique")
    if train_examples < 2:
        raise ValueError("train_examples must be at least 2")

    train_pairs, held_pairs = _task_grid()
    per_seed = []
    for seed in seeds:
        task_examples = []
        for index, (mi, ti) in enumerate(train_pairs):
            hidden = MOTIFS[mi] + (TAILS[ti],)
            examples, _ = _task_examples(hidden, seed + index, train_examples)
            task_examples.append(examples)

        discovery = discover_joint_library(
            task_examples,
            max_depth=3,
            max_phrase_length=2,
            max_shared_phrases=8,
            min_task_support=3,
        )
        library = discovery["library"]
        global_chosen, global_phrases, global_selection_evaluations = (
            select_candidates_by_global_compression_cost(
                discovery["candidate_sets"],
                max_phrase_length=2,
                min_task_support=3,
                max_sweeps=4,
            )
        )
        global_learning = learn_library(
            global_chosen, min_frequency=3, max_primitive_length=2, max_primitives=8
        )
        phrase_learning = learn_library(
            discovery["chosen_programs"],
            min_frequency=3,
            max_primitive_length=2,
            max_primitives=8,
        )
        global_library = global_learning.library
        baseline_exact = equal_depth_exact = library_exact = global_exact = 0
        baseline_solved = equal_depth_solved = library_solved = global_solved = 0
        baseline_candidates = []
        equal_depth_candidates = []
        library_candidates = []
        global_candidates = []

        for index, (mi, ti) in enumerate(held_pairs):
            hidden = MOTIFS[mi] + (TAILS[ti],)
            examples, heldout = _task_examples(
                hidden, seed + 1000 + index, train_examples
            )

            baseline = synthesize(examples, max_depth=3)
            baseline_candidates.append(baseline.programs_examined)
            if baseline.program is not None:
                baseline_solved += 1
                if all(baseline.apply(x) == y for x, y in heldout):
                    baseline_exact += 1

            equal_depth = synthesize(examples, max_depth=2)
            equal_depth_candidates.append(equal_depth.programs_examined)
            if equal_depth.program is not None:
                equal_depth_solved += 1
                if all(equal_depth.apply(x) == y for x, y in heldout):
                    equal_depth_exact += 1

            candidate = synthesize_with_library(examples, library, max_depth=2)
            library_candidates.append(candidate.programs_examined)
            if candidate.program is not None:
                library_solved += 1
                if all(candidate.apply(x, library) == y for x, y in heldout):
                    library_exact += 1

            global_candidate = synthesize_with_library(examples, global_library, max_depth=2)
            global_candidates.append(global_candidate.programs_examined)
            if global_candidate.program is not None:
                global_solved += 1
                if all(global_candidate.apply(x, global_library) == y for x, y in heldout):
                    global_exact += 1

        per_seed.append({
            "seed": seed,
            "training_tasks": len(train_pairs),
            "heldout_tasks": len(held_pairs),
            "library": {key: list(value) for key, value in library.items()},
            "selected_phrases": [list(value) for value in discovery["selected_phrases"]],
            "library_primitive_count": len(library),
            "library_definition_tokens": discovery["library_definition_tokens"],
            "training_candidates_examined": discovery["candidates_examined_total"],
            "discovery_elapsed_ms": discovery["enumeration_elapsed_ms"],
            "baseline_solved": baseline_solved,
            "baseline_exact": baseline_exact,
            "baseline_candidates_mean": mean(baseline_candidates),
            "equal_depth_solved": equal_depth_solved,
            "equal_depth_exact": equal_depth_exact,
            "equal_depth_candidates_mean": mean(equal_depth_candidates),
            "library_solved": library_solved,
            "library_exact": library_exact,
            "library_candidates_mean": mean(library_candidates),
            "library_vs_baseline_exact_delta": library_exact - baseline_exact,
            "library_vs_equal_depth_exact_delta": library_exact - equal_depth_exact,
            "global_library": {key: list(value) for key, value in global_library.items()},
            "global_selected_phrases": [list(value) for value in global_phrases],
            "global_library_primitive_count": len(global_library),
            "global_library_definition_tokens": sum(len(body) + 1 for body in global_library.values()),
            "global_encoded_program_tokens": sum(map(len, global_learning.compressed_programs)),
            "global_total_description_tokens": global_learning.compressed_token_count + len(global_library),
            "phrase_library_total_description_tokens": phrase_learning.compressed_token_count + len(discovery["library"]),
            "global_vs_phrase_description_delta": (
                global_learning.compressed_token_count + len(global_library)
                - phrase_learning.compressed_token_count - len(discovery["library"])
            ),
            "global_selection_candidate_evaluations": global_selection_evaluations,
            "global_solved": global_solved,
            "global_exact": global_exact,
            "global_candidates_mean": mean(global_candidates),
            "global_vs_baseline_exact_delta": global_exact - baseline_exact,
            "global_vs_equal_depth_exact_delta": global_exact - equal_depth_exact,
        })

    deltas = [row["library_vs_baseline_exact_delta"] for row in per_seed]
    equal_deltas = [row["library_vs_equal_depth_exact_delta"] for row in per_seed]
    global_deltas = [row["global_vs_baseline_exact_delta"] for row in per_seed]
    global_equal_deltas = [row["global_vs_equal_depth_exact_delta"] for row in per_seed]
    summary = {
        "seed_count": len(per_seed),
        "heldout_total": sum(row["heldout_tasks"] for row in per_seed),
        "baseline_exact_total": sum(row["baseline_exact"] for row in per_seed),
        "equal_depth_exact_total": sum(row["equal_depth_exact"] for row in per_seed),
        "library_exact_total": sum(row["library_exact"] for row in per_seed),
        "global_library_exact_total": sum(row["global_exact"] for row in per_seed),
        "median_global_library_primitive_count": median(row["global_library_primitive_count"] for row in per_seed),
        "seeds_global_library_nonempty": sum(row["global_library_primitive_count"] > 0 for row in per_seed),
        "median_global_vs_baseline_delta": median(global_deltas),
        "seeds_global_better_than_depth3": sum(delta > 0 for delta in global_deltas),
        "seeds_global_tied_with_depth3": sum(delta == 0 for delta in global_deltas),
        "seeds_global_worse_than_depth3": sum(delta < 0 for delta in global_deltas),
        "median_global_vs_equal_depth_delta": median(global_equal_deltas),
        "median_global_selection_candidate_evaluations": median(row["global_selection_candidate_evaluations"] for row in per_seed),
        "median_global_total_description_tokens": median(row["global_total_description_tokens"] for row in per_seed),
        "median_phrase_total_description_tokens": median(row["phrase_library_total_description_tokens"] for row in per_seed),
        "median_global_vs_phrase_description_delta": median(row["global_vs_phrase_description_delta"] for row in per_seed),
        "median_global_candidate_count_ratio_to_depth2": median(row["global_candidates_mean"] / max(row["equal_depth_candidates_mean"], 1) for row in per_seed),
        "median_library_primitive_count": median(
            row["library_primitive_count"] for row in per_seed
        ),
        "seeds_with_nonempty_library": sum(
            row["library_primitive_count"] > 0 for row in per_seed
        ),
        "median_library_vs_baseline_delta": median(deltas),
        "seeds_library_better_than_depth3": sum(delta > 0 for delta in deltas),
        "seeds_library_tied_with_depth3": sum(delta == 0 for delta in deltas),
        "seeds_library_worse_than_depth3": sum(delta < 0 for delta in deltas),
        "median_library_vs_equal_depth_delta": median(equal_deltas),
        "seeds_library_better_than_depth2": sum(delta > 0 for delta in equal_deltas),
        "seeds_library_tied_with_depth2": sum(delta == 0 for delta in equal_deltas),
        "seeds_library_worse_than_depth2": sum(delta < 0 for delta in equal_deltas),
        "median_candidate_count_ratio_library_to_depth2": median(
            row["library_candidates_mean"] / max(row["equal_depth_candidates_mean"], 1)
            for row in per_seed
        ),
    }
    return {
        "configuration": {
            "seeds": list(seeds),
            "train_examples_per_task": train_examples,
            "training_tasks_per_seed": len(train_pairs),
            "heldout_compositions_per_seed": len(held_pairs),
            "candidate_depth": 3,
            "baseline_depth": 3,
            "equal_depth_control": 2,
            "library_synthesis_depth": 2,
            "selection": "compare phrase-ranked selection with global compression-cost coordinate descent over exact-fit candidate sets",
        },
        "summary": summary,
        "per_seed": per_seed,
        "scope_warning": (
            "Synthetic known nine-operator DSL and six held-out compositions. "
            "Candidate-set enumeration and joint selection are bounded to "
            "depth three. Results do not establish open-ended operator "
            "invention, real-world program synthesis, or execution speedup."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=list(range(20261217, 20261247)))
    parser.add_argument("--train-examples", type=int, default=6)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    payload = json.dumps(run(seeds=args.seeds, train_examples=args.train_examples), indent=2)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
