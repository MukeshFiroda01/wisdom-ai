"""Compare tuple-key reference and depth-adaptive prefix caches on identical workloads."""
from __future__ import annotations

import json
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
    candidates = []
    cache = {}
    examined = checks = applications = 0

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
            for example_index, (_, expected) in enumerate(examples):
                checks += 1
                if state_for(candidate, example_index) != expected:
                    break
            else:
                candidates.append(candidate)
    return candidates, examined, checks, applications


def _peak(fn):
    tracemalloc.start()
    try:
        fn()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def run(seeds=tuple(range(20261219, 20261229)), depths=(2, 3, 4, 5), repeats=5):
    if len(seeds) < 2 or repeats < 3:
        raise ValueError("Need at least two seeds and three timing repeats")
    rows = []
    for depth in depths:
        for seed in seeds:
            rng = random.Random(seed + depth * 1000)
            target = tuple(rng.choice(tuple(OPERATORS)) for _ in range(depth))
            inputs = [tuple(rng.randint(-9, 9) for _ in range(rng.randint(3, 7))) for _ in range(4)]
            examples = tuple((x, execute(target, x)) for x in inputs)
            old = lambda: _tuple_key_reference(examples, depth, OPERATORS)
            new = lambda: _enumerate_version_space_prefix_shared(examples, depth, OPERATORS)
            old_result, new_result = old(), new()
            if old_result != new_result:
                raise AssertionError(f"Candidate or counter mismatch at depth={depth}, seed={seed}")
            old_times, new_times = [], []
            for i in range(repeats):
                calls = ((old, old_times), (new, new_times)) if i % 2 == 0 else ((new, new_times), (old, old_times))
                for fn, samples in calls:
                    start = time.perf_counter_ns()
                    fn()
                    samples.append((time.perf_counter_ns() - start) / 1e6)
            rows.append({
                "depth": depth, "seed": seed,
                "tuple_key_median_ms": statistics.median(old_times),
                "adaptive_key_median_ms": statistics.median(new_times),
                "tuple_key_peak_bytes": _peak(old),
                "adaptive_key_peak_bytes": _peak(new),
                "exact_result_equivalence": True,
            })
    grouped = {}
    for depth in depths:
        subset = [r for r in rows if r["depth"] == depth]
        memory_savings = [(r["tuple_key_peak_bytes"] - r["adaptive_key_peak_bytes"]) / r["tuple_key_peak_bytes"] for r in subset]
        time_savings = [(r["tuple_key_median_ms"] - r["adaptive_key_median_ms"]) / r["tuple_key_median_ms"] for r in subset]
        grouped[str(depth)] = {
            "seed_count": len(subset),
            "mean_tuple_key_peak_bytes": statistics.mean(r["tuple_key_peak_bytes"] for r in subset),
            "mean_integer_key_peak_bytes": statistics.mean(r["integer_key_peak_bytes"] for r in subset),
            "mean_peak_allocation_saving_fraction": statistics.mean(memory_savings),
            "mean_tuple_key_median_ms": statistics.mean(r["tuple_key_median_ms"] for r in subset),
            "mean_integer_key_median_ms": statistics.mean(r["integer_key_median_ms"] for r in subset),
            "mean_wall_time_saving_fraction": statistics.mean(time_savings),
        }
    return {
        "comparison": "tuple-key reference vs depth-adaptive cache (tuple at depths 2-4, integer at depth 5+)",
        "seeds": list(seeds), "depths": list(depths), "timing_repeats": repeats,
        "by_depth": grouped, "raw": rows,
        "limitations": ["Synthetic known-DSL workloads only.", "tracemalloc is Python allocation, not RSS.", "No energy measurement."],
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
