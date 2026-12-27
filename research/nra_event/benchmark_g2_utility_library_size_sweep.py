"""G2 parameter sweep: utility-greedy reusable-library capacity.

Each library size is selected using training tasks only. The same seed-specific
training examples and held-out tasks are reused across sizes for paired
comparisons. This is a predeclared sensitivity sweep, not a post-hoc winner
selection rule.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Sequence

import numpy as np

from research.nra_event.benchmark_cross_task_utility_library import _select_by_cross_task_utility
from research.nra_event.benchmark_g2_support_ranked_selector import _ci, _evaluate_method
from research.nra_event.benchmark_g2_unseen_compositions import HELDOUT_PROGRAMS, TRAIN_PROGRAMS, _examples

DEFAULT_SEEDS = tuple(range(20261201, 20261231))
DEFAULT_LIBRARY_SIZES = (4, 8, 12, 16)


def run(
    seeds: Sequence[int] = DEFAULT_SEEDS,
    *,
    library_sizes: Sequence[int] = DEFAULT_LIBRARY_SIZES,
    heldout_limit: int | None = None,
) -> dict:
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        raise ValueError("at least two unique seeds are required")
    if not library_sizes or any(type(size) is not int or size < 1 for size in library_sizes):
        raise ValueError("library sizes must be positive integers")
    if len(set(library_sizes)) != len(library_sizes):
        raise ValueError("library sizes must be unique")
    if heldout_limit is not None and not 1 <= heldout_limit <= len(HELDOUT_PROGRAMS):
        raise ValueError("heldout_limit outside the held-out task range")

    selected_programs = HELDOUT_PROGRAMS if heldout_limit is None else HELDOUT_PROGRAMS[:heldout_limit]
    per_seed = []
    for seed in seeds:
        task_examples = []
        for index, program in enumerate(TRAIN_PROGRAMS):
            examples, _ = _examples(program, seed * 1009 + index, 6, 8)
            task_examples.append(examples)
        baseline_cpu_started = time.process_time()
        baseline = _evaluate_method(selected_programs, seed)
        baseline_cpu_ms = (time.process_time() - baseline_cpu_started) * 1000.0
        size_rows = []
        for size in library_sizes:
            started = time.perf_counter()
            selection_cpu_started = time.process_time()
            selection = _select_by_cross_task_utility(
                task_examples,
                max_depth=3,
                min_task_support=3,
                max_primitives=size,
            )
            selection_wall_ms = (time.perf_counter() - started) * 1000.0
            selection_cpu_ms = (time.process_time() - selection_cpu_started) * 1000.0
            serialization_wall_started = time.perf_counter()
            serialization_cpu_started = time.process_time()
            serialized_library = json.dumps(
                selection["library"], sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
            serialization_wall_ms = (time.perf_counter() - serialization_wall_started) * 1000.0
            serialization_cpu_ms = (time.process_time() - serialization_cpu_started) * 1000.0
            reuse_cpu_started = time.process_time()
            evaluated = _evaluate_method(
                selected_programs, seed, library=selection["library"]
            )
            reuse_cpu_ms = (time.process_time() - reuse_cpu_started) * 1000.0
            total_lifecycle_wall_ms = (
                selection_wall_ms + serialization_wall_ms + evaluated["reuse_wall_ms"]
            )
            total_lifecycle_cpu_ms = selection_cpu_ms + serialization_cpu_ms + reuse_cpu_ms
            baseline_wall_ms = baseline["reuse_wall_ms"]
            size_rows.append({
                "max_library_size": size,
                "selected_macro_count": len(selection["selected_phrases"]),
                "selected_phrases": [list(p) for p in selection["selected_phrases"]],
                "training_tasks_solved_before": selection["baseline_training_utility"]["solved"],
                "training_tasks_solved_after": selection["final_training_utility"]["solved"],
                "candidate_phrase_count": selection["candidate_phrase_count"],
                "candidate_programs_examined": selection["candidate_programs_examined"],
                "selection_wall_ms": selection_wall_ms,
                "selection_cpu_ms": selection_cpu_ms,
                "candidate_discovery_wall_ms": selection["discovery_wall_ms"],
                "candidate_discovery_cpu_ms": selection["discovery_cpu_ms"],
                "selection_utility_wall_ms": selection["selection_utility_wall_ms"],
                "selection_utility_cpu_ms": selection["selection_utility_cpu_ms"],
                "library_storage_bytes": len(serialized_library),
                "serialization_wall_ms": serialization_wall_ms,
                "serialization_cpu_ms": serialization_cpu_ms,
                "reuse_cpu_ms": reuse_cpu_ms,
                "total_lifecycle_wall_ms": total_lifecycle_wall_ms,
                "total_lifecycle_cpu_ms": total_lifecycle_cpu_ms,
                "baseline_wall_ms": baseline_wall_ms,
                "baseline_cpu_ms": baseline_cpu_ms,
                "end_to_end_wall_saving_fraction": (
                    (baseline_wall_ms - total_lifecycle_wall_ms) / baseline_wall_ms
                    if baseline_wall_ms else None
                ),
                "end_to_end_cpu_saving_fraction": (
                    (baseline_cpu_ms - total_lifecycle_cpu_ms) / baseline_cpu_ms
                    if baseline_cpu_ms else None
                ),
                "reuse": evaluated,
            })
        per_seed.append({
            "seed": seed,
            "training_tasks": len(TRAIN_PROGRAMS),
            "heldout_tasks": len(selected_programs),
            "baseline": baseline,
            "library_sizes": size_rows,
        })

    summaries = {}
    for size in library_sizes:
        rates = [
            next(row for row in seed["library_sizes"] if row["max_library_size"] == size)["reuse"]["exact_rate"]
            for seed in per_seed
        ]
        baseline_rates = [seed["baseline"]["exact_rate"] for seed in per_seed]
        deltas = [a - b for a, b in zip(rates, baseline_rates)]
        summaries[str(size)] = {
            "max_library_size": size,
            "mean_selected_macro_count": float(np.mean([
                next(row for row in seed["library_sizes"] if row["max_library_size"] == size)["selected_macro_count"]
                for seed in per_seed
            ])),
            "mean_exact_rate": float(np.mean(rates)),
            "seed_cluster_95_ci": _ci(rates, 20261400 + size),
            "paired_delta_vs_direct_depth3": float(np.mean(deltas)),
            "paired_delta_seed_cluster_95_ci": _ci(deltas, 20261500 + size),
            "mean_training_tasks_solved_after": float(np.mean([
                next(row for row in seed["library_sizes"] if row["max_library_size"] == size)["training_tasks_solved_after"]
                for seed in per_seed
            ])),
            "mean_selection_wall_ms": float(np.mean([
                next(row for row in seed["library_sizes"] if row["max_library_size"] == size)["selection_wall_ms"]
                for seed in per_seed
            ])),
            "mean_total_lifecycle_wall_ms": float(np.mean([
                next(row for row in seed["library_sizes"] if row["max_library_size"] == size)["total_lifecycle_wall_ms"]
                for seed in per_seed
            ])),
            "mean_end_to_end_wall_saving_fraction": float(np.mean([
                next(row for row in seed["library_sizes"] if row["max_library_size"] == size)["end_to_end_wall_saving_fraction"]
                for seed in per_seed
            ])),
            "end_to_end_wall_saving_seed_cluster_95_ci": _ci([
                next(row for row in seed["library_sizes"] if row["max_library_size"] == size)["end_to_end_wall_saving_fraction"]
                for seed in per_seed
            ], 20261600 + size),
            "mean_end_to_end_cpu_saving_fraction": float(np.mean([
                next(row for row in seed["library_sizes"] if row["max_library_size"] == size)["end_to_end_cpu_saving_fraction"]
                for seed in per_seed
            ])),
            "mean_library_storage_bytes": float(np.mean([
                next(row for row in seed["library_sizes"] if row["max_library_size"] == size)["library_storage_bytes"]
                for seed in per_seed
            ])),
        }
    return {
        "protocol": {
            "seeds": list(seeds),
            "seed_count": len(seeds),
            "training_programs_per_seed": len(TRAIN_PROGRAMS),
            "heldout_programs_per_seed": len(selected_programs),
            "library_sizes_predeclared": list(library_sizes),
            "selection": "existing cross-task utility greedy; candidate generation and utility measured on training examples only",
            "paired_design": "same seed-specific training examples and held-out tasks for every library size",
            "heldout_never_used_for_selection": True,
            "primary_metric": "exact held-out program success on all eight held-out examples",
            "lifecycle_cost": "candidate discovery + utility selection + library serialization + held-out reuse; CPU and wall time reported separately",
            "storage": "serialized library bytes reported per seed and capacity",
            "bootstrap_unit": "independent seed",
            "bootstrap_replicates": 20000,
        },
        "baseline_mean_exact_rate": float(np.mean([seed["baseline"]["exact_rate"] for seed in per_seed])),
        "baseline_seed_cluster_95_ci": _ci([seed["baseline"]["exact_rate"] for seed in per_seed], 20261399),
        "summaries_by_library_size": summaries,
        "per_seed": per_seed,
        "scope_warning": "Synthetic supplied nine-operator DSL only; library-size sensitivity does not establish open-world primitive invention or the frozen 95% unseen-task criterion.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=list(DEFAULT_SEEDS))
    parser.add_argument("--library-sizes", nargs="+", type=int, default=list(DEFAULT_LIBRARY_SIZES))
    parser.add_argument("--heldout-limit", type=int, default=None)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = run(tuple(args.seeds), library_sizes=tuple(args.library_sizes), heldout_limit=args.heldout_limit)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(payload["summaries_by_library_size"], indent=2))
