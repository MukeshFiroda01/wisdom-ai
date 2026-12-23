"""G5 cost sensitivity for active version-space queries.

This extends the existing bounded version-space benchmark across independent
seeds and accounts separately for local compute and external oracle latency.
Latency scenarios are an explicit cost model, not measured remote API latency;
therefore this experiment can guide deployment break-even decisions but cannot
by itself establish a G5 pass.
"""
from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path
from typing import Sequence

import numpy as np

from research.nra_event.benchmark_active_version_space import run as run_version_space

DEFAULT_SEEDS = tuple(range(20280301, 20280331))
ORACLE_LATENCY_MS = (0.0, 1.0, 10.0, 100.0, 1000.0)
BOOTSTRAP_REPLICATES = 10_000


def run_seed(seed: int, tasks: int = 100) -> dict:
    result = run_version_space(
        seed=seed,
        tasks=tasks,
        train_examples=2,
        query_pool_size=40,
        heldout_size=100,
        max_depth=2,
        signature_probe_size=16,
        target_depth=2,
    )
    policies = result["policies"]
    rows = {}
    for name in ("active", "fixed", "behavior_uniform", "mdl_behavior"):
        row = policies[name]
        rows[name] = {
            "heldout_exact_tasks": row["heldout_exact_tasks"],
            "resolved_tasks": row["resolved_tasks_on_finite_query_pool"],
            "mean_oracle_queries": row["mean_oracle_queries"],
            "mean_local_wall_ms": row["mean_end_to_end_wall_ms_per_task"],
            "mean_local_cpu_ms": row["mean_end_to_end_cpu_ms_per_task"],
            "mean_program_evaluations": row["mean_program_evaluations_per_task"],
            "mean_remaining_candidates": row["mean_remaining_candidates"],
        }
    return {
        "seed": seed,
        "tasks": tasks,
        "query_pool_size": 40,
        "independent_signature_probe_size": 16,
        "heldout_examples_per_task": 100,
        "target_depth": 2,
        "policies": rows,
    }


def summarize(rows: Sequence[dict], bootstrap_replicates: int = BOOTSTRAP_REPLICATES) -> dict:
    if len(rows) < 2 or bootstrap_replicates < 1000:
        raise ValueError("at least two seeds and 1000 bootstrap replicates are required")
    methods = ("active", "fixed", "behavior_uniform", "mdl_behavior")
    rng = np.random.default_rng(20281225)
    indices = rng.integers(0, len(rows), size=(bootstrap_replicates, len(rows)))

    exact_summary = {}
    for method in methods:
        exact = np.asarray([
            row["policies"][method]["heldout_exact_tasks"] / row["tasks"]
            for row in rows
        ], dtype=float)
        draws = exact[indices].mean(axis=1)
        exact_summary[method] = {
            "mean_heldout_exact_rate": float(exact.mean()),
            "seed_bootstrap_95_ci": [float(x) for x in np.quantile(draws, [0.025, 0.975])],
        }

    cost_sensitivity = []
    for latency in ORACLE_LATENCY_MS:
        per_seed = []
        for row in rows:
            active = row["policies"]["active"]
            fixed = row["policies"]["fixed"]
            active_cost = active["mean_local_wall_ms"] + active["mean_oracle_queries"] * latency
            fixed_cost = fixed["mean_local_wall_ms"] + fixed["mean_oracle_queries"] * latency
            saving = (fixed_cost - active_cost) / fixed_cost if fixed_cost > 0 else 0.0
            per_seed.append({
                "seed": row["seed"],
                "active_cost_ms_per_task": active_cost,
                "fixed_cost_ms_per_task": fixed_cost,
                "saving_fraction": saving,
            })
        savings = np.asarray([item["saving_fraction"] for item in per_seed], dtype=float)
        draws = savings[indices].mean(axis=1)
        cost_sensitivity.append({
            "assumed_oracle_latency_ms": latency,
            "mean_active_cost_ms_per_task": float(np.mean([x["active_cost_ms_per_task"] for x in per_seed])),
            "mean_fixed_cost_ms_per_task": float(np.mean([x["fixed_cost_ms_per_task"] for x in per_seed])),
            "mean_cost_saving_fraction": float(savings.mean()),
            "seed_bootstrap_95_ci": [float(x) for x in np.quantile(draws, [0.025, 0.975])],
        })

    active_queries = np.asarray([r["policies"]["active"]["mean_oracle_queries"] for r in rows])
    fixed_queries = np.asarray([r["policies"]["fixed"]["mean_oracle_queries"] for r in rows])
    active_local = np.asarray([r["policies"]["active"]["mean_local_wall_ms"] for r in rows])
    fixed_local = np.asarray([r["policies"]["fixed"]["mean_local_wall_ms"] for r in rows])
    query_delta = fixed_queries - active_queries
    local_penalty = active_local - fixed_local
    break_even = [
        float(penalty / delta) if delta > 0 and penalty > 0 else 0.0
        for penalty, delta in zip(local_penalty, query_delta)
    ]
    return {
        "seed_count": len(rows),
        "tasks_per_seed": rows[0]["tasks"],
        "heldout_exact_rates": exact_summary,
        "active_vs_fixed": {
            "mean_active_oracle_queries": float(active_queries.mean()),
            "mean_fixed_oracle_queries": float(fixed_queries.mean()),
            "mean_query_reduction_fraction": float(
                np.mean((fixed_queries - active_queries) / np.maximum(fixed_queries, 1e-12))
            ),
            "mean_active_local_wall_ms": float(active_local.mean()),
            "mean_fixed_local_wall_ms": float(fixed_local.mean()),
            "median_break_even_oracle_latency_ms": float(statistics.median(break_even)),
        },
        "oracle_latency_cost_sensitivity": cost_sensitivity,
        "g5_gate_note": (
            "Only the 0 ms row is measured local runtime. Non-zero oracle-latency rows are modeled "
            "scenarios, not observed remote latency. The frozen G5 floor is not passed by a modeled "
            "scenario; deployment-specific external costs must be measured before gate consideration."
        ),
    }


def run_many(seeds: Sequence[int] = DEFAULT_SEEDS, tasks: int = 100) -> dict:
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        raise ValueError("at least two unique seeds are required")
    if tasks < 1:
        raise ValueError("tasks must be positive")
    rows = [run_seed(seed, tasks) for seed in seeds]
    return {
        "protocol": {
            "seeds": list(seeds),
            "independent_seed_count": len(seeds),
            "tasks_per_seed": tasks,
            "training_examples": 2,
            "query_pool_size": 40,
            "independent_signature_probe_size": 16,
            "heldout_examples_per_task": 100,
            "target_program_depth": 2,
            "policies": ["active", "fixed", "behavior_uniform", "mdl_behavior"],
            "oracle_latency_scenarios_ms": list(ORACLE_LATENCY_MS),
            "bootstrap_unit": "independent seed",
            "bootstrap_replicates": BOOTSTRAP_REPLICATES,
        },
        "summary": summarize(rows),
        "per_seed": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=list(DEFAULT_SEEDS))
    parser.add_argument("--tasks", type=int, default=100)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(run_many(tuple(args.seeds), args.tasks), indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
