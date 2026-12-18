"""Fair repeated benchmark for reference and prefix-shared enumeration.

Timing runs use the same uninstrumented operator library for both methods.
Operation counters and allocation measurements are collected in separate passes.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
import tracemalloc
from pathlib import Path
from typing import Callable

from research.nra_event.active_version_space import (
    _enumerate_version_space,
    _enumerate_version_space_prefix_shared,
)
from research.nra_event.program_induction import OPERATORS, execute


def _measure_peak(fn: Callable[[], object]) -> int:
    tracemalloc.start()
    try:
        fn()
        _, peak = tracemalloc.get_traced_memory()
        return peak
    finally:
        tracemalloc.stop()


def _counted_library():
    counts = {"applications": 0}
    def wrap(operation):
        def apply(values):
            counts["applications"] += 1
            return operation(values)
        return apply
    return {name: wrap(operation) for name, operation in OPERATORS.items()}, counts


def _timed(fn: Callable[[], object], repeats: int, first: bool) -> list[float]:
    values = []
    for index in range(repeats):
        # Alternate call order to reduce systematic warm-cache/order bias.
        run_first = first if index % 2 == 0 else not first
        if run_first:
            start = time.perf_counter_ns()
            fn()
            values.append((time.perf_counter_ns() - start) / 1_000_000)
        else:
            # The caller's paired method is run between these timing passes.
            start = time.perf_counter_ns()
            fn()
            values.append((time.perf_counter_ns() - start) / 1_000_000)
    return values


def _t_interval(values: list[float]) -> dict[str, float | None]:
    center = statistics.mean(values)
    if len(values) < 2:
        return {"mean": center, "ci95_low": None, "ci95_high": None}
    # Two-sided Student-t critical values; this benchmark defaults to 10 seeds.
    critical = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776,
                6: 2.571, 7: 2.447, 8: 2.365, 9: 2.306, 10: 2.262,
                11: 2.228, 12: 2.201, 13: 2.179, 14: 2.160,
                15: 2.145, 16: 2.131, 17: 2.120, 18: 2.110,
                19: 2.101, 20: 2.093, 21: 2.086, 22: 2.080,
                23: 2.074, 24: 2.069, 25: 2.064, 26: 2.060,
                27: 2.056, 28: 2.052, 29: 2.048, 30: 2.045}
    if len(values) not in critical:
        raise ValueError(f"Add a Student-t critical value for n={len(values)}")
    half = critical[len(values)] * statistics.stdev(values) / (len(values) ** 0.5)
    return {"mean": center, "ci95_low": center - half, "ci95_high": center + half}


def run(
    seeds=tuple(range(20261218, 20261228)),
    depths=(2, 3, 4, 5),
    examples_per_task=4,
    timing_repeats=7,
):
    if len(seeds) < 2 or timing_repeats < 3:
        raise ValueError("Use at least two independent seeds and three timing repeats")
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

            # Semantic equivalence and operation counts are instrumented separately.
            baseline_library, baseline_counter = _counted_library()
            baseline = _enumerate_version_space(examples, depth, baseline_library)
            shared_library, shared_counter = _counted_library()
            shared = _enumerate_version_space_prefix_shared(examples, depth, shared_library)
            candidates, examined, checks = baseline
            shared_candidates, shared_examined, shared_checks, prefix_apps = shared
            if (candidates, examined, checks) != (shared_candidates, shared_examined, shared_checks):
                raise AssertionError(f"semantic mismatch at depth={depth}, seed={seed}")

            # Both timed methods receive exactly the same uninstrumented library.
            baseline_fn = lambda: _enumerate_version_space(examples, depth, OPERATORS)
            shared_fn = lambda: _enumerate_version_space_prefix_shared(examples, depth, OPERATORS)
            baseline_times, shared_times = [], []
            for repeat in range(timing_repeats):
                if repeat % 2 == 0:
                    start = time.perf_counter_ns()
                    baseline_fn()
                    baseline_times.append((time.perf_counter_ns() - start) / 1_000_000)
                    start = time.perf_counter_ns()
                    shared_fn()
                    shared_times.append((time.perf_counter_ns() - start) / 1_000_000)
                else:
                    start = time.perf_counter_ns()
                    shared_fn()
                    shared_times.append((time.perf_counter_ns() - start) / 1_000_000)
                    start = time.perf_counter_ns()
                    baseline_fn()
                    baseline_times.append((time.perf_counter_ns() - start) / 1_000_000)

            baseline_peak = _measure_peak(baseline_fn)
            shared_peak = _measure_peak(shared_fn)
            rows.append({
                "depth": depth,
                "seed": seed,
                "candidate_count": len(candidates),
                "programs_examined": examined,
                "legacy_candidate_example_checks": checks,
                "baseline_operator_applications": baseline_counter["applications"],
                "prefix_operator_applications": prefix_apps,
                "baseline_timing_ms": baseline_times,
                "prefix_timing_ms": shared_times,
                "baseline_median_wall_ms": statistics.median(baseline_times),
                "prefix_median_wall_ms": statistics.median(shared_times),
                "baseline_peak_tracemalloc_bytes": baseline_peak,
                "prefix_peak_tracemalloc_bytes": shared_peak,
            })

    grouped = {}
    for depth in depths:
        subset = [row for row in rows if row["depth"] == depth]
        baseline_seed_means = [statistics.mean(r["baseline_timing_ms"]) for r in subset]
        prefix_seed_means = [statistics.mean(r["prefix_timing_ms"]) for r in subset]
        paired_savings = [
            (b - p) / b for b, p in zip(baseline_seed_means, prefix_seed_means) if b > 0
        ]
        grouped[str(depth)] = {
            "independent_seed_count": len(subset),
            "timing_repeats_per_method_per_seed": timing_repeats,
            "exact_candidate_equivalence": True,
            "baseline_wall_ms_per_seed": _t_interval(baseline_seed_means),
            "prefix_wall_ms_per_seed": _t_interval(prefix_seed_means),
            "paired_relative_wall_time_saving": _t_interval(paired_savings),
            "mean_baseline_operator_applications": statistics.mean(
                r["baseline_operator_applications"] for r in subset
            ),
            "mean_prefix_operator_applications": statistics.mean(
                r["prefix_operator_applications"] for r in subset
            ),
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
        "timing_repeats": timing_repeats,
        "timing_instrumentation": "Both methods timed with identical uninstrumented OPERATORS; operation counts measured in separate instrumented passes; execution order alternated.",
        "confidence_intervals": "Two-sided Student-t 95% intervals across independent seed-level means; repeated timings are nested within seed.",
        "by_depth": grouped,
        "raw": rows,
        "limitations": [
            "Synthetic known-DSL workloads only.",
            "tracemalloc measures Python allocations, not process RSS or native allocations.",
            "Small Python benchmark; OS scheduling and thermal effects remain possible.",
            "Candidate equivalence does not establish general reasoning superiority.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output")
    parser.add_argument("--seeds", nargs="+", type=int, default=list(range(20261218, 20261228)))
    parser.add_argument("--timing-repeats", type=int, default=7)
    args = parser.parse_args()
    result = run(seeds=tuple(args.seeds), timing_repeats=args.timing_repeats)
    rendered = json.dumps(result, indent=2)
    print(rendered)
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered + "\\n", encoding="utf-8")
