"""Paired multi-seed evaluation of I/O-to-program discovery with library reuse.

Wraps the existing shared-mechanism benchmark with independent seeds. Each
seed learns a reusable library from training I/O demonstrations and evaluates
held-out compositions against direct synthesis. This is a synthetic DSL
benchmark, not open-ended program induction.
"""
from __future__ import annotations

import argparse
import json
from statistics import mean, median
from typing import Sequence

from research.nra_event.benchmark_shared_mechanism_discovery import run as run_single


def run(
    *,
    seeds: Sequence[int] = tuple(range(20261217, 20261247)),
    train_examples: int = 6,
) -> dict:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be non-empty and unique")
    if train_examples < 2:
        raise ValueError("train_examples must be at least 2")

    per_seed = []
    for seed in seeds:
        result = run_single(seed=seed, train_examples=train_examples)
        baseline = result["baseline"]
        shared = result["shared_library"]
        per_seed.append({
            "seed": seed,
            "training_tasks": result["training_tasks"],
            "training_tasks_synthesized": result["training_tasks_synthesized"],
            "heldout_compositions": result["heldout_compositions"],
            "baseline_solved": baseline["solved"],
            "baseline_exact": baseline["heldout_exact"],
            "baseline_candidates_mean": baseline["mean_candidates"],
            "library_solved": shared["solved"],
            "library_exact": shared["heldout_exact"],
            "library_candidates_mean": shared["mean_candidates"],
            "paired_exact_delta": shared["heldout_exact"] - baseline["heldout_exact"],
            "library_primitive_count": len(result["learned_library"]),
            "library_definition_tokens_with_declarations": sum(
                len(body) + 1 for body in result["learned_library"].values()
            ),
        })

    deltas = [row["paired_exact_delta"] for row in per_seed]
    candidate_ratios = [
        row["library_candidates_mean"] / max(row["baseline_candidates_mean"], 1)
        for row in per_seed
    ]
    summary = {
        "seed_count": len(per_seed),
        "baseline_exact_total": sum(row["baseline_exact"] for row in per_seed),
        "library_exact_total": sum(row["library_exact"] for row in per_seed),
        "heldout_total": sum(row["heldout_compositions"] for row in per_seed),
        "median_paired_exact_delta": median(deltas),
        "mean_paired_exact_delta": mean(deltas),
        "seeds_library_better": sum(delta > 0 for delta in deltas),
        "seeds_tied": sum(delta == 0 for delta in deltas),
        "seeds_library_worse": sum(delta < 0 for delta in deltas),
        "median_candidate_count_ratio_library_to_baseline": median(candidate_ratios),
        "median_library_primitive_count": median(
            row["library_primitive_count"] for row in per_seed
        ),
        "median_library_definition_tokens_with_declarations": median(
            row["library_definition_tokens_with_declarations"] for row in per_seed
        ),
    }
    return {
        "configuration": {
            "seeds": list(seeds),
            "train_examples_per_task": train_examples,
            "dsl": "fixed 9-operator list transformation DSL",
            "heldout_design": "six motif/tail compositions withheld from training",
            "baseline_search_depth": 3,
            "library_search_depth": 2,
        },
        "summary": summary,
        "per_seed": per_seed,
        "scope_warning": (
            "Synthetic known DSL and finite held-out composition grid. "
            "Candidate counts are not wall-clock speedups. The benchmark does "
            "not establish open-ended operator invention or generalization "
            "outside this DSL."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=list(range(20261217, 20261247)))
    parser.add_argument("--train-examples", type=int, default=6)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    payload = json.dumps(
        run(seeds=args.seeds, train_examples=args.train_examples),
        indent=2,
    )
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(payload + "\\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
