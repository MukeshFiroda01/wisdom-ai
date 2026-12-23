"""Compare program-uniform and behavior-normalized version-space query policies.

Probe inputs are generated independently from train, query, and held-out sets.
Finite signatures are observational partitions only, never global equivalence proofs.
"""
from __future__ import annotations

import argparse
import json
import random
import tracemalloc
from time import perf_counter, process_time
from pathlib import Path
from statistics import mean, median

from research.nra_event.active_version_space import synthesize_by_version_space_queries
from research.nra_event.program_induction import OPERATORS, execute


def _execute_with_library(program, values, library):
    state = tuple(values)
    for name in program:
        state = tuple(library[name](state))
    return state


def _inputs(rng: random.Random, count: int) -> list[tuple[int, ...]]:
    values: list[tuple[int, ...]] = []
    while len(values) < count:
        item = tuple(rng.randint(-9, 9) for _ in range(rng.randint(3, 7)))
        if item not in values:
            values.append(item)
    return values


def run(seed: int = 20261218, tasks: int = 100, train_examples: int = 4,
        query_pool_size: int = 40, heldout_size: int = 100, max_depth: int = 3,
        signature_probe_size: int = 16, target_depth: int = 2,
        redundant_aliases: int = 0, measure_memory: bool = False):
    if not isinstance(measure_memory, bool):
        raise ValueError("measure_memory must be a bool")
    if redundant_aliases < 0:
        raise ValueError("redundant_aliases must be non-negative")
    if target_depth < 1 or target_depth > max_depth:
        raise ValueError("target_depth must be between 1 and max_depth")
    if min(tasks, train_examples, query_pool_size, heldout_size, signature_probe_size) < 1:
        raise ValueError("all benchmark counts must be positive")
    rng = random.Random(seed)
    names = tuple(OPERATORS)
    library = dict(OPERATORS)
    for alias_index in range(redundant_aliases):
        source_name = names[alias_index % len(names)]
        library[f"alias_{alias_index}_{source_name}"] = OPERATORS[source_name]
    policies = ("active", "fixed", "behavior_uniform", "mdl_behavior")
    policy_order_counts = {name: [0] * len(policies) for name in policies}
    records = {name: {
        "queries": [], "resolved": 0, "exact": 0, "remaining": [],
        "elapsed": [], "end_to_end_wall": [], "end_to_end_cpu": [], "examined": [], "signature_evaluations": [], "program_evaluations": [], "heldout_evaluations": [], "peak_python_heap_bytes": [],
    } for name in policies}

    tracing_started_here = measure_memory and not tracemalloc.is_tracing()
    if tracing_started_here:
        tracemalloc.start()

    for task_index in range(tasks):
        hidden = tuple(rng.choice(names) for _ in range(target_depth))
        # Slice one unique pool so train/query/probe/held-out are disjoint.
        all_x = _inputs(rng, train_examples + query_pool_size + signature_probe_size + heldout_size)
        i0 = train_examples
        i1 = i0 + query_pool_size
        i2 = i1 + signature_probe_size
        train_x, query_x = all_x[:i0], all_x[i0:i1]
        probes, heldout_x = all_x[i1:i2], all_x[i2:]
        train = [(x, execute(hidden, x)) for x in train_x]
        heldout = [(x, execute(hidden, x)) for x in heldout_x]
        oracle = lambda x, program=hidden: execute(program, x)

        # Rotate policy order across tasks so each policy occupies each timing
        # position equally often when tasks is divisible by the policy count.
        shift = task_index % len(policies)
        task_policy_order = policies[shift:] + policies[:shift]
        for position, policy in enumerate(task_policy_order):
            policy_order_counts[policy][position] += 1
            kwargs = {"signature_inputs": probes} if policy in ("behavior_uniform", "mdl_behavior") else {}
            memory_baseline_bytes = 0
            if measure_memory:
                memory_baseline_bytes, _prior_peak = tracemalloc.get_traced_memory()
                tracemalloc.reset_peak()
            wall_started = perf_counter()
            cpu_started = process_time()
            result = synthesize_by_version_space_queries(
                train, query_x, oracle, max_depth=max_depth,
                max_queries=query_pool_size, strategy=policy,
                operator_library=library, **kwargs,
            )
            row = records[policy]
            if measure_memory:
                _current_bytes, _peak_bytes = tracemalloc.get_traced_memory()
                row["peak_python_heap_bytes"].append(max(0, _peak_bytes - memory_baseline_bytes))
            row["queries"].append(result.oracle_queries)
            row["resolved"] += int(result.resolved_on_query_pool)
            heldout_evaluations = 0
            heldout_exact = result.program is not None
            if result.program is not None:
                for x, y in heldout:
                    heldout_evaluations += 1
                    if _execute_with_library(result.program, x, library) != y:
                        heldout_exact = False
                        break
            row["exact"] += int(heldout_exact)
            row["heldout_evaluations"].append(heldout_evaluations)
            row["end_to_end_wall"].append((perf_counter() - wall_started) * 1000.0)
            row["end_to_end_cpu"].append((process_time() - cpu_started) * 1000.0)
            row["remaining"].append(result.remaining_candidates)
            row["elapsed"].append(result.elapsed_ms)
            row["examined"].append(result.programs_examined)
            row["signature_evaluations"].append(result.signature_evaluations)
            row["program_evaluations"].append(result.program_evaluations)

    if tracing_started_here:
        tracemalloc.stop()

    summary = {}
    for policy, row in records.items():
        summary[policy] = {
            "mean_oracle_queries": mean(row["queries"]),
            "median_oracle_queries": median(row["queries"]),
            "resolved_tasks_on_finite_query_pool": row["resolved"],
            "heldout_exact_tasks": row["exact"],
            "mean_remaining_candidates": mean(row["remaining"]),
            "mean_synthesis_elapsed_ms_per_task": mean(row["elapsed"]),
            "total_synthesis_elapsed_ms": sum(row["elapsed"]),
            "mean_end_to_end_wall_ms_per_task": mean(row["end_to_end_wall"]),
            "total_end_to_end_wall_ms": sum(row["end_to_end_wall"]),
            "mean_end_to_end_cpu_ms_per_task": mean(row["end_to_end_cpu"]),
            "total_end_to_end_cpu_ms": sum(row["end_to_end_cpu"]),
            "mean_programs_examined_per_task": mean(row["examined"]),
            "total_programs_examined": sum(row["examined"]),
            "total_signature_evaluations": sum(row["signature_evaluations"]),
            "total_program_evaluations": sum(row["program_evaluations"]),
            "mean_program_evaluations_per_task": mean(row["program_evaluations"]),
            "total_heldout_evaluations": sum(row["heldout_evaluations"]),
            "mean_peak_python_heap_bytes_per_task": (mean(row["peak_python_heap_bytes"]) if row["peak_python_heap_bytes"] else None),
            "median_peak_python_heap_bytes_per_task": (median(row["peak_python_heap_bytes"]) if row["peak_python_heap_bytes"] else None),
            "max_peak_python_heap_bytes": (max(row["peak_python_heap_bytes"]) if row["peak_python_heap_bytes"] else None),
            "total_measured_candidate_and_heldout_evaluations": sum(row["program_evaluations"]) + sum(row["heldout_evaluations"]),
            "per_task_oracle_queries": row["queries"],
        }

    baseline = summary["fixed"]["mean_oracle_queries"]
    for policy, row in summary.items():
        row["query_reduction_vs_fixed_order"] = (
            (baseline - row["mean_oracle_queries"]) / baseline if baseline else 0.0
        )

    return {
        "seed": seed, "tasks": tasks,
        "training_examples_per_task": train_examples,
        "query_pool_size": query_pool_size,
        "independent_signature_probe_size": signature_probe_size,
        "heldout_examples_per_task": heldout_size,
        "operator_count": len(names), "grammar_operator_count": len(library),
        "redundant_aliases": redundant_aliases, "max_program_depth": max_depth,
        "memory_profiling_enabled": measure_memory,
        "memory_measurement_scope": "incremental peak Python heap during synthesis above the pre-call traced-memory baseline; excludes native NumPy allocations and OS-level RSS" if measure_memory else None,
        "target_composition_depth": target_depth,
        "policies": summary,
        "policy_order_counts_by_position": policy_order_counts,
        "policy_ordering": "balanced cyclic rotation across task indices",
        "warning": (
            "Synthetic bounded-composition targets in a known DSL. Probe signatures "
            "are finite observational equivalence only. This does not test open-ended "
            "primitive invention or establish general superiority. Added aliases are exact duplicate callables; finite probe classes can still contain globally distinct programs, so class-level normalization is not assumed to remove every within-class alias bias."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=20261218)
    parser.add_argument("--tasks", type=int, default=100)
    parser.add_argument("--train-examples", type=int, default=4)
    parser.add_argument("--query-pool-size", type=int, default=40)
    parser.add_argument("--heldout-size", type=int, default=100)
    parser.add_argument("--max-depth", type=int, default=3)
    parser.add_argument("--target-depth", type=int, default=2)
    parser.add_argument("--signature-probe-size", type=int, default=16)
    parser.add_argument("--redundant-aliases", type=int, default=0)
    parser.add_argument("--measure-memory", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.seed, args.tasks, args.train_examples,
                 args.query_pool_size, args.heldout_size, args.max_depth,
                 args.signature_probe_size, args.target_depth, args.redundant_aliases,
                 args.measure_memory)
    rendered = json.dumps(result, indent=2)
    print(rendered)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
