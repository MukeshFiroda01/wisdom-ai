"""Three-way tuple, integer, and depth-adaptive prefix-cache benchmark."""
from __future__ import annotations

import json
import math
import random
import statistics
import time
import tracemalloc
from itertools import product
from pathlib import Path

from research.nra_event.active_version_space import _enumerate_version_space_prefix_shared
from research.nra_event.program_induction import OPERATORS, execute


def _tuple_key_reference(examples, max_depth, library):
    names = tuple(library)
    candidates, examined, checks, applications = [], 0, 0, 0
    cache = {}

    def state_for(prefix, example_index):
        nonlocal applications
        key = (prefix, example_index)
        if key in cache:
            return cache[key]
        if not prefix:
            state = tuple(examples[example_index][0])
        else:
            state = tuple(library[prefix[-1]](state_for(prefix[:-1], example_index)))
            applications += 1
        cache[key] = state
        return state

    if all(x == y for x, y in examples):
        candidates.append(())
    for depth in range(1, max_depth + 1):
        for candidate in product(names, repeat=depth):
            examined += 1
            for i, (_, expected) in enumerate(examples):
                checks += 1
                if state_for(candidate, i) != expected:
                    break
            else:
                candidates.append(candidate)
    return candidates, examined, checks, applications


def _integer_key_reference(examples, max_depth, library):
    if max_depth < 0:
        raise ValueError("max_depth must be non-negative")
    names = tuple(library)
    name_ids = {name: index for index, name in enumerate(names)}
    count, base = len(examples), len(names)
    offsets, level_size = [0], 1
    for _ in range(max_depth):
        offsets.append(offsets[-1] + level_size * count)
        level_size *= base
    candidates, examined, checks, applications = [], 0, 0, 0
    cache = {}

    def state_for(code, depth, example_index):
        nonlocal applications
        key = offsets[depth] + code * count + example_index
        if key in cache:
            return cache[key]
        if depth == 0:
            state = tuple(examples[example_index][0])
        else:
            parent, op_id = divmod(code, base)
            state = tuple(library[names[op_id]](state_for(parent, depth - 1, example_index)))
            applications += 1
        cache[key] = state
        return state

    if all(x == y for x, y in examples):
        candidates.append(())
    for depth in range(1, max_depth + 1):
        for candidate in product(names, repeat=depth):
            examined += 1
            code = 0
            for name in candidate:
                code = code * base + name_ids[name]
            for i, (_, expected) in enumerate(examples):
                checks += 1
                if state_for(code, depth, i) != expected:
                    break
            else:
                candidates.append(candidate)
    return candidates, examined, checks, applications


def _adaptive_reference(examples, max_depth, library):
    return _enumerate_version_space_prefix_shared(examples, max_depth, library)


def _peak(fn):
    tracemalloc.start()
    try:
        fn()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def _mean_ci(values):
    mean = statistics.mean(values)
    if len(values) < 2:
        return {"mean": mean, "ci95_low": None, "ci95_high": None}
    # Two-sided 95% Student-t critical values, with linear interpolation.
    table = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571,
             7: 2.447, 8: 2.365, 9: 2.306, 10: 2.262, 11: 2.228,
             12: 2.201, 13: 2.179, 14: 2.160, 15: 2.145, 16: 2.131,
             17: 2.120, 18: 2.110, 19: 2.101, 20: 2.093, 25: 2.064,
             30: 2.045, 40: 2.023, 60: 2.000, 120: 1.980}
    df = len(values) - 1
    keys = sorted(table)
    if df in table:
        critical = table[df]
    elif df < keys[0]:
        critical = table[keys[0]]
    elif df > keys[-1]:
        critical = 1.96
    else:
        lo = max(k for k in keys if k < df)
        hi = min(k for k in keys if k > df)
        critical = table[lo] + (table[hi] - table[lo]) * (df - lo) / (hi - lo)
    half = critical * statistics.stdev(values) / math.sqrt(len(values))
    return {"mean": mean, "ci95_low": mean - half, "ci95_high": mean + half}


def _paired_saving(reference, candidate):
    return (reference - candidate) / reference


def run(seeds=tuple(range(20261219, 20261229)), depths=(2, 3, 4, 5), repeats=5):
    if len(seeds) < 2 or repeats < 3:
        raise ValueError("Need at least two seeds and three timing repeats")
    methods = {
        "tuple": _tuple_key_reference,
        "integer": _integer_key_reference,
        "adaptive": _adaptive_reference,
    }
    rows = []
    for depth in depths:
        for seed in seeds:
            rng = random.Random(seed + depth * 1000)
            target = tuple(rng.choice(tuple(OPERATORS)) for _ in range(depth))
            inputs = [tuple(rng.randint(-9, 9) for _ in range(rng.randint(3, 7))) for _ in range(4)]
            examples = tuple((x, execute(target, x)) for x in inputs)
            results = {name: (lambda fn=fn: fn(examples, depth, OPERATORS)) for name, fn in methods.items()}
            reference = results["tuple"]()
            for name in ("integer", "adaptive"):
                if results[name]() != reference:
                    raise AssertionError(f"{name} candidate/counter mismatch at depth={depth}, seed={seed}")
            times = {name: [] for name in methods}
            order = ("tuple", "integer", "adaptive")
            for repeat in range(repeats):
                sequence = order if repeat % 2 == 0 else tuple(reversed(order))
                for name in sequence:
                    start = time.perf_counter_ns()
                    results[name]()
                    times[name].append((time.perf_counter_ns() - start) / 1e6)
            peaks = {name: _peak(results[name]) for name in methods}
            rows.append({
                "depth": depth, "seed": seed,
                **{f"{name}_median_ms": statistics.median(times[name]) for name in methods},
                **{f"{name}_peak_bytes": peaks[name] for name in methods},
                "exact_result_equivalence": True,
            })

    grouped = {}
    for depth in depths:
        subset = [r for r in rows if r["depth"] == depth]
        comparisons = {}
        for candidate in ("integer", "adaptive"):
            time_savings = [_paired_saving(r["tuple_median_ms"], r[f"{candidate}_median_ms"]) for r in subset]
            memory_savings = [_paired_saving(r["tuple_peak_bytes"], r[f"{candidate}_peak_bytes"]) for r in subset]
            comparisons[candidate] = {
                "runtime_saving_fraction": _mean_ci(time_savings),
                "peak_allocation_saving_fraction": _mean_ci(memory_savings),
            }
        grouped[str(depth)] = {
            "seed_count": len(subset),
            "methods": {
                name: {
                    "mean_median_ms": statistics.mean(r[f"{name}_median_ms"] for r in subset),
                    "mean_peak_bytes": statistics.mean(r[f"{name}_peak_bytes"] for r in subset),
                } for name in methods
            },
            "paired_vs_tuple": comparisons,
        }
    return {
        "comparison": "tuple-only vs integer-only vs depth-adaptive (tuple at depths 2-4, integer at depth 5+)",
        "seeds": list(seeds), "depths": list(depths), "timing_repeats": repeats,
        "by_depth": grouped, "raw": rows,
        "limitations": [
            "Synthetic known-DSL workloads only.",
            "tracemalloc is Python allocation, not process RSS.",
            "No energy measurement; timings are local microbenchmarks.",
            "Adaptive threshold is fixed at maximum search depth five.",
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
