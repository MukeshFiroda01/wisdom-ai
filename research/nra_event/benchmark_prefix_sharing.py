"""Controlled benchmark for reference versus prefix-shared version-space enumeration."""
from __future__ import annotations

import argparse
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


def _measure_peak(fn):
    tracemalloc.start()
    try:
        result = fn()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return result, peak


def run(seeds=(20261218, 20261219), depths=(2, 3, 4, 5), examples_per_task=4):
    rows = []
    for depth in depths:
        for seed in seeds:
            rng = random.Random(seed + depth * 1000)
            target = tuple(rng.choice(tuple(OPERATORS)) for _ in range(depth))
            inputs = [
                tuple(rng.randint(-9, 9) for _ in range(rng.randint(3, 7)))
                for _ in range(examples_per_task)
            ]
            examples = tuple((x, execute(target, x)) for x in inputs)

            baseline_calls = 0
            def counted(name):
                operation = OPERATORS[name]
                def apply(values):
                    nonlocal baseline_calls
                    baseline_calls += 1
                    return operation(values)
                return apply

            baseline_library = {name: counted(name) for name in OPERATORS}
            start = time.perf_counter()
            baseline = _enumerate_version_space(examples, depth, baseline_library)
            baseline_wall_ms = (time.perf_counter() - start) * 1000
            (_, baseline_peak) = _measure_peak(
                lambda: _enumerate_version_space(examples, depth, OPERATORS)
            )

            start = time.perf_counter()
            shared = _enumerate_version_space_prefix_shared(examples, depth, OPERATORS)
            shared_wall_ms = (time.perf_counter() - start) * 1000
            (_, shared_peak) = _measure_peak(
                lambda: _enumerate_version_space_prefix_shared(examples, depth, OPERATORS)
            )

            candidates, examined, checks = baseline
            shared_candidates, shared_examined, shared_checks, prefix_apps = shared
            if (candidates, examined, checks) != (
                shared_candidates, shared_examined, shared_checks
            ):
                raise AssertionError(
                    f"semantic mismatch at depth={depth}, seed={seed}"
                )
            rows.append({
                "depth": depth,
                "seed": seed,
                "candidate_count": len(candidates),
                "programs_examined": examined,
                "legacy_candidate_example_checks": checks,
                "baseline_operator_applications": baseline_calls,
                "prefix_operator_applications": prefix_apps,
                "baseline_wall_ms": baseline_wall_ms,
                "prefix_wall_ms": shared_wall_ms,
                "baseline_peak_tracemalloc_bytes": baseline_peak,
                "prefix_peak_tracemalloc_bytes": shared_peak,
            })
    grouped = {}
    for depth in depths:
        subset = [row for row in rows if row["depth"] == depth]
        grouped[str(depth)] = {
            "tasks": len(subset),
            "exact_candidate_equivalence": True,
            "mean_baseline_operator_applications": statistics.mean(
                r["baseline_operator_applications"] for r in subset
            ),
            "mean_prefix_operator_applications": statistics.mean(
                r["prefix_operator_applications"] for r in subset
            ),
            "mean_baseline_wall_ms": statistics.mean(r["baseline_wall_ms"] for r in subset),
            "mean_prefix_wall_ms": statistics.mean(r["prefix_wall_ms"] for r in subset),
            "mean_baseline_peak_tracemalloc_bytes": statistics.mean(
                r["baseline_peak_tracemalloc_bytes"] for r in subset
            ),
            "mean_prefix_peak_tracemalloc_bytes": statistics.mean(
                r["prefix_peak_tracemalloc_bytes"] for r in subset
            ),
        }
    return {
        "method": "reference full-program enumeration vs recursive prefix-state reuse",
        "seeds": list(seeds),
        "depths": list(depths),
        "examples_per_task": examples_per_task,
        "by_depth": grouped,
        "raw": rows,
        "limitations": [
            "Synthetic known-DSL workloads only.",
            "tracemalloc measures Python allocations, not process RSS or native allocations.",
            "Wall times are small-run measurements and require repeated independent confirmation.",
            "Candidate equivalence does not establish general reasoning superiority.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output")
    args = parser.parse_args()
    result = run()
    rendered = json.dumps(result, indent=2)
    print(rendered)
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered + "\\n", encoding="utf-8")
