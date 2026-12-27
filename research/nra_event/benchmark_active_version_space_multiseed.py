"""Multi-seed paired cost audit for active version-space query policies.

The independent unit for uncertainty is the seed, not individual tasks.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean, stdev

import numpy as np

from research.nra_event.benchmark_active_version_space import run


METRICS = {
    "end_to_end_wall_saving_fraction": (
        "mean_end_to_end_wall_ms_per_task",
        "saving",
    ),
    "end_to_end_cpu_saving_fraction": (
        "mean_end_to_end_cpu_ms_per_task",
        "saving",
    ),
    "oracle_query_saving_fraction": (
        "mean_oracle_queries",
        "saving",
    ),
    "program_evaluation_saving_fraction": (
        "mean_program_evaluations_per_task",
        "saving",
    ),
    "heldout_exact_task_rate_delta": (
        "heldout_exact_tasks",
        "delta",
    ),
}


def _seed_metrics(result: dict) -> dict[str, float]:
    active = result["policies"]["active"]
    fixed = result["policies"]["fixed"]
    values = {}
    for metric, (field, kind) in METRICS.items():
        if kind == "saving":
            denominator = fixed[field]
            values[metric] = (
                (denominator - active[field]) / denominator
                if denominator else 0.0
            )
        else:
            values[metric] = (
                active[field] - fixed[field]
            ) / result["tasks"]
    return values


def run_many(
    seeds: list[int],
    *,
    tasks: int = 100,
    train_examples: int = 4,
    query_pool_size: int = 40,
    heldout_size: int = 100,
    max_depth: int = 3,
    signature_probe_size: int = 16,
    target_depth: int = 2,
    redundant_aliases: int = 0,
    bootstrap_replicates: int = 10000,
    measure_memory: bool = False,
) -> dict:
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        raise ValueError("at least two unique independent seeds are required")
    if bootstrap_replicates < 1000:
        raise ValueError("bootstrap_replicates must be at least 1000")

    results = [
        run(
            seed=seed,
            tasks=tasks,
            train_examples=train_examples,
            query_pool_size=query_pool_size,
            heldout_size=heldout_size,
            max_depth=max_depth,
            signature_probe_size=signature_probe_size,
            target_depth=target_depth,
            redundant_aliases=redundant_aliases,
            measure_memory=measure_memory,
        )
        for seed in seeds
    ]
    per_seed = [_seed_metrics(result) for result in results]
    rng = np.random.default_rng(20261221)
    summary = {}
    for metric in METRICS:
        values = np.asarray([row[metric] for row in per_seed], dtype=float)
        sample_indices = rng.integers(
            0, len(values), size=(bootstrap_replicates, len(values))
        )
        bootstrap_means = values[sample_indices].mean(axis=1)
        summary[metric] = {
            "mean": float(values.mean()),
            "sd_across_seeds": float(values.std(ddof=1)),
            "paired_seed_bootstrap_95_ci": [
                float(np.quantile(bootstrap_means, 0.025)),
                float(np.quantile(bootstrap_means, 0.975)),
            ],
            "per_seed": values.tolist(),
        }

    memory_summary = {}
    if measure_memory:
        for policy in ("active", "fixed", "behavior_uniform", "mdl_behavior"):
            values = np.asarray([
                result["policies"][policy]["mean_peak_python_heap_bytes_per_task"]
                for result in results
            ], dtype=float)
            memory_draws = rng.integers(
                0, len(values), size=(bootstrap_replicates, len(values))
            )
            memory_means = values[memory_draws].mean(axis=1)
            memory_summary[policy] = {
                "mean_peak_python_heap_bytes_per_task": float(values.mean()),
                "seed_bootstrap_95_ci": [
                    float(np.quantile(memory_means, 0.025)),
                    float(np.quantile(memory_means, 0.975)),
                ],
                "max_peak_python_heap_bytes": max(
                    result["policies"][policy]["max_peak_python_heap_bytes"]
                    for result in results
                ),
            }

    return {
        "memory_summary": memory_summary if measure_memory else None,
        "seeds": seeds,
        "n_independent_seeds": len(seeds),
        "tasks_per_seed": tasks,
        "total_task_seed_units": tasks * len(seeds),
        "bootstrap_replicates": bootstrap_replicates,
        "bootstrap_unit": "independent seed; paired active-vs-fixed within seed",
        "comparison": "active policy versus fixed-order policy",
        "memory_profiling_enabled": measure_memory,
        "memory_measurement_scope": "incremental Python tracemalloc peak above pre-call baseline; excludes native NumPy allocations and OS-level RSS" if measure_memory else None,
        "summary": summary,
        "per_seed_policy_order_counts": [
            result["policy_order_counts_by_position"] for result in results
        ],
        "per_seed_policy_metrics": [
            {
                policy: {
                    "mean_end_to_end_wall_ms_per_task": result["policies"][policy]["mean_end_to_end_wall_ms_per_task"],
                    "mean_end_to_end_cpu_ms_per_task": result["policies"][policy]["mean_end_to_end_cpu_ms_per_task"],
                    "mean_oracle_queries": result["policies"][policy]["mean_oracle_queries"],
                    "mean_program_evaluations_per_task": result["policies"][policy]["mean_program_evaluations_per_task"],
                    "heldout_exact_tasks": result["policies"][policy]["heldout_exact_tasks"],
                    "mean_peak_python_heap_bytes_per_task": result["policies"][policy]["mean_peak_python_heap_bytes_per_task"],
                    "max_peak_python_heap_bytes": result["policies"][policy]["max_peak_python_heap_bytes"],
                }
                for policy in ("active", "fixed", "behavior_uniform", "mdl_behavior")
            }
            for result in results
        ],
        "limitations": [
            "Synthetic bounded-composition targets in a known DSL; not open-ended primitive invention.",
            "Wall time and CPU time are measured in-process and can still be affected by shared-runner noise.",
            "The Python tracemalloc peak excludes native NumPy allocations and OS-level RSS; energy and persistent library storage are not measured.",
            "The seed bootstrap quantifies between-seed variation for this generator, not domain-level variation.",
            "A G5 pass requires the frozen end-to-end cost criterion and full discovery/setup/storage/reuse accounting.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, required=True)
    parser.add_argument("--tasks", type=int, default=100)
    parser.add_argument("--train-examples", type=int, default=4)
    parser.add_argument("--query-pool-size", type=int, default=40)
    parser.add_argument("--heldout-size", type=int, default=100)
    parser.add_argument("--max-depth", type=int, default=3)
    parser.add_argument("--target-depth", type=int, default=2)
    parser.add_argument("--signature-probe-size", type=int, default=16)
    parser.add_argument("--redundant-aliases", type=int, default=0)
    parser.add_argument("--bootstrap-replicates", type=int, default=10000)
    parser.add_argument("--measure-memory", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run_many(
        args.seeds,
        tasks=args.tasks,
        train_examples=args.train_examples,
        query_pool_size=args.query_pool_size,
        heldout_size=args.heldout_size,
        max_depth=args.max_depth,
        signature_probe_size=args.signature_probe_size,
        target_depth=args.target_depth,
        redundant_aliases=args.redundant_aliases,
        bootstrap_replicates=args.bootstrap_replicates,
        measure_memory=args.measure_memory,
    )
    rendered = json.dumps(result, indent=2)
    print(rendered)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
