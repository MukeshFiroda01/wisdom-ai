"""Measure correctness, runtime, and Python allocation under bounded prefix-cache budgets."""
from __future__ import annotations

import json
import random
import statistics
import time
import tracemalloc
from pathlib import Path

from research.nra_event.active_version_space import (
    _enumerate_version_space,
    _enumerate_version_space_prefix_shared,
)
from research.nra_event.program_induction import OPERATORS, execute


def _measure(fn):
    start = time.perf_counter_ns()
    result = fn()
    elapsed = (time.perf_counter_ns() - start) / 1e6
    tracemalloc.start()
    try:
        fn()
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return result, elapsed, peak


def run(
    seeds=tuple(range(20261219, 20261229)),
    depths=(2, 3, 4, 5),
    cache_limits=(0, 16, 64, 256, 1024, None),
    repeats=5,
):
    if len(seeds) < 2 or repeats < 3:
        raise ValueError("Need at least two seeds and three timing repeats")
    rows = []
    for depth in depths:
        for seed in seeds:
            rng = random.Random(seed + depth * 1000)
            target = tuple(rng.choice(tuple(OPERATORS)) for _ in range(depth))
            inputs = [tuple(rng.randint(-9, 9) for _ in range(rng.randint(3, 7))) for _ in range(4)]
            examples = tuple((x, execute(target, x)) for x in inputs)
            reference = _enumerate_version_space(examples, depth, OPERATORS)
            for limit in cache_limits:
                fn = lambda limit=limit: _enumerate_version_space_prefix_shared(
                    examples, depth, OPERATORS, max_cache_entries=limit
                )
                result = fn()
                if result[:3] != reference:
                    raise AssertionError(f"Candidate/counter mismatch depth={depth}, seed={seed}, limit={limit}")
                samples = []
                for _ in range(repeats):
                    _, elapsed, _ = _measure(fn)
                    samples.append(elapsed)
                _, _, peak = _measure(fn)
                rows.append({
                    "depth": depth,
                    "seed": seed,
                    "cache_limit": "unlimited" if limit is None else limit,
                    "median_ms": statistics.median(samples),
                    "peak_tracemalloc_bytes": peak,
                    "operator_applications": result[3],
                    "exact_candidate_and_counter_equivalence": True,
                })
    grouped = {}
    for depth in depths:
        depth_rows = [r for r in rows if r["depth"] == depth]
        grouped[str(depth)] = {}
        for limit in cache_limits:
            key = "unlimited" if limit is None else str(limit)
            subset = [
                r for r in depth_rows
                if ("unlimited" if r["cache_limit"] == "unlimited" else str(r["cache_limit"])) == key
            ]
            grouped[str(depth)][key] = {
                "mean_median_ms": statistics.mean(r["median_ms"] for r in subset),
                "mean_peak_tracemalloc_bytes": statistics.mean(r["peak_tracemalloc_bytes"] for r in subset),
                "mean_operator_applications": statistics.mean(r["operator_applications"] for r in subset),
            }
    return {
        "seeds": list(seeds),
        "depths": list(depths),
        "cache_limits": ["unlimited" if x is None else x for x in cache_limits],
        "timing_repeats": repeats,
        "by_depth": grouped,
        "raw": rows,
        "limitations": [
            "Synthetic known-DSL workloads only.",
            "tracemalloc measures Python allocations, not process RSS.",
            "No energy measurement; timings are local microbenchmarks.",
            "Cache limits count entries, not bytes.",
        ],
    }


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run()
    rendered = json.dumps(result, indent=2)
    print(rendered)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
