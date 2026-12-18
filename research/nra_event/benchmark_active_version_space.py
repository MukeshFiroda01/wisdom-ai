"""Compare active query selection with fixed-order version-space queries."""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from statistics import mean

from research.nra_event.active_version_space import synthesize_by_version_space_queries
from research.nra_event.program_induction import OPERATORS, execute


def _inputs(rng: random.Random, count: int) -> list[tuple[int, ...]]:
    values: list[tuple[int, ...]] = []
    while len(values) < count:
        item = tuple(rng.randint(-9, 9) for _ in range(rng.randint(3, 7)))
        if item not in values:
            values.append(item)
    return values


def run(seed: int = 20261218, tasks: int = 100, train_examples: int = 2,
        query_pool_size: int = 40, heldout_size: int = 100, max_depth: int = 2):
    rng = random.Random(seed)
    names = tuple(OPERATORS)
    active_queries, fixed_queries = [], []
    active_exact, fixed_exact = 0, 0
    active_resolved, fixed_resolved = 0, 0
    active_remaining, fixed_remaining = [], []
    active_elapsed, fixed_elapsed = [], []
    active_examined, fixed_examined = [], []
    for _ in range(tasks):
        hidden = (rng.choice(names),)
        samples = _inputs(rng, train_examples + query_pool_size + heldout_size)
        train = [(x, execute(hidden, x)) for x in samples[:train_examples]]
        query_pool = samples[train_examples:train_examples + query_pool_size]
        heldout = [(x, execute(hidden, x)) for x in samples[train_examples + query_pool_size:]]
        oracle = lambda x, program=hidden: execute(program, x)

        active = synthesize_by_version_space_queries(
            train, query_pool, oracle, max_depth=max_depth,
            max_queries=query_pool_size, strategy="active",
        )
        fixed = synthesize_by_version_space_queries(
            train, query_pool, oracle, max_depth=max_depth,
            max_queries=query_pool_size, strategy="fixed",
        )
        active_queries.append(active.oracle_queries)
        fixed_queries.append(fixed.oracle_queries)
        active_resolved += int(active.resolved_on_query_pool)
        fixed_resolved += int(fixed.resolved_on_query_pool)
        active_remaining.append(active.remaining_candidates)
        fixed_remaining.append(fixed.remaining_candidates)
        active_elapsed.append(active.elapsed_ms)
        fixed_elapsed.append(fixed.elapsed_ms)
        active_examined.append(active.programs_examined)
        fixed_examined.append(fixed.programs_examined)
        active_exact += int(active.program is not None and all(execute(active.program, x) == y for x, y in heldout))
        fixed_exact += int(fixed.program is not None and all(execute(fixed.program, x) == y for x, y in heldout))

    return {
        "seed": seed,
        "tasks": tasks,
        "training_examples_per_task": train_examples,
        "query_pool_size": query_pool_size,
        "heldout_examples_per_task": heldout_size,
        "operator_count": len(names),
        "max_program_depth": max_depth,
        "active": {
            "mean_oracle_queries": mean(active_queries),
            "median_oracle_queries": sorted(active_queries)[len(active_queries) // 2],
            "resolved_tasks_on_finite_query_pool": active_resolved,
            "heldout_exact_tasks": active_exact,
            "mean_remaining_candidates": mean(active_remaining),
            "mean_elapsed_ms_per_task": mean(active_elapsed),
            "total_elapsed_ms": sum(active_elapsed),
            "mean_programs_examined_per_task": mean(active_examined),
            "total_programs_examined": sum(active_examined),
            "per_task_oracle_queries": active_queries,
        },
        "fixed_order": {
            "mean_oracle_queries": mean(fixed_queries),
            "median_oracle_queries": sorted(fixed_queries)[len(fixed_queries) // 2],
            "resolved_tasks_on_finite_query_pool": fixed_resolved,
            "heldout_exact_tasks": fixed_exact,
            "mean_remaining_candidates": mean(fixed_remaining),
            "mean_elapsed_ms_per_task": mean(fixed_elapsed),
            "total_elapsed_ms": sum(fixed_elapsed),
            "mean_programs_examined_per_task": mean(fixed_examined),
            "total_programs_examined": sum(fixed_examined),
            "per_task_oracle_queries": fixed_queries,
        },
        "active_query_reduction_fraction": (mean(fixed_queries) - mean(active_queries)) / mean(fixed_queries) if mean(fixed_queries) else 0.0,
        "warning": (
            "Synthetic one-operator tasks in a known nine-operator DSL. "
            "Finite-pool resolution is not formal verification; this does not "
            "test open-ended primitive invention or establish general superiority."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=20261218)
    parser.add_argument("--tasks", type=int, default=100)
    parser.add_argument("--train-examples", type=int, default=2)
    parser.add_argument("--query-pool-size", type=int, default=40)
    parser.add_argument("--heldout-size", type=int, default=100)
    parser.add_argument("--max-depth", type=int, default=2)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.seed, args.tasks, args.train_examples,
                 args.query_pool_size, args.heldout_size, args.max_depth)
    rendered = json.dumps(result, indent=2)
    print(rendered)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\\n", encoding="utf-8")
