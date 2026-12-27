"""Confirmatory paired benchmark for bounded prefix-state reuse."""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
import tracemalloc
from pathlib import Path

import numpy as np

from research.nra_event.active_version_space import (
    _enumerate_version_space,
    _enumerate_version_space_prefix_shared,
)
from research.nra_event.program_induction import OPERATORS, execute

DEFAULT_SEEDS = tuple(range(20261219, 20261249))
DEPTHS = (2, 3, 4, 5)
CACHE_LIMIT = 64
REPEATS = 7
BOOTSTRAP_REPLICATES = 20_000


def _timed(fn) -> float:
    start = time.perf_counter_ns()
    fn()
    return (time.perf_counter_ns() - start) / 1e6


def _peak_bytes(fn) -> int:
    tracemalloc.start()
    try:
        fn()
        return int(tracemalloc.get_traced_memory()[1])
    finally:
        tracemalloc.stop()


def _bootstrap_mean_ci(values: list[float], seed: int, replicates: int) -> list[float]:
    array = np.asarray(values, dtype=np.float64)
    if array.ndim != 1 or array.size < 10 or not np.all(np.isfinite(array)):
        raise ValueError("at least ten finite seed-level values are required")
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, array.size, size=(replicates, array.size))
    draws = array[indices].mean(axis=1)
    low, high = np.quantile(draws, [0.025, 0.975])
    return [float(low), float(high)]


def run(
    seeds=DEFAULT_SEEDS,
    depths=DEPTHS,
    cache_limit=CACHE_LIMIT,
    repeats=REPEATS,
    bootstrap_replicates=BOOTSTRAP_REPLICATES,
) -> dict:
    if len(seeds) < 10 or len(set(seeds)) != len(seeds):
        raise ValueError("at least ten unique seeds are required")
    if tuple(depths) != DEPTHS:
        raise ValueError("confirmatory workload must include depths 2, 3, 4, 5 in order")
    if cache_limit < 1 or repeats < 5 or bootstrap_replicates < 1000:
        raise ValueError("cache_limit >=1, repeats >=5, bootstrap_replicates >=1000 required")

    raw = []
    for depth in depths:
        for seed in seeds:
            rng = random.Random(seed + depth * 1000)
            target = tuple(rng.choice(tuple(OPERATORS)) for _ in range(depth))
            inputs = [
                tuple(rng.randint(-9, 9) for _ in range(rng.randint(3, 7)))
                for _ in range(4)
            ]
            examples = tuple((x, execute(target, x)) for x in inputs)
            reference = _enumerate_version_space(examples, depth, OPERATORS)
            no_cache = lambda: _enumerate_version_space_prefix_shared(
                examples, depth, OPERATORS, max_cache_entries=0
            )
            bounded = lambda: _enumerate_version_space_prefix_shared(
                examples, depth, OPERATORS, max_cache_entries=cache_limit
            )
            baseline_result = no_cache()
            bounded_result = bounded()
            if baseline_result[:3] != reference or bounded_result[:3] != reference:
                raise AssertionError(f"exact candidate/counter mismatch depth={depth}, seed={seed}")
            if baseline_result[:3] != bounded_result[:3]:
                raise AssertionError(f"cache changes result depth={depth}, seed={seed}")

            # Warm both policies; alternate execution order to reduce drift.
            no_cache()
            bounded()
            samples = {"no_cache": [], "bounded": []}
            order_rng = random.Random(seed ^ (depth << 20) ^ 0x64B0)
            for repeat in range(repeats):
                order = ["no_cache", "bounded"]
                if order_rng.random() < 0.5:
                    order.reverse()
                for policy in order:
                    samples[policy].append(_timed(no_cache if policy == "no_cache" else bounded))
            peak_no_cache = _peak_bytes(no_cache)
            peak_bounded = _peak_bytes(bounded)
            med_no_cache = statistics.median(samples["no_cache"])
            med_bounded = statistics.median(samples["bounded"])
            saving = 1.0 - med_bounded / med_no_cache if med_no_cache > 0 else float("nan")
            raw.append({
                "seed": seed,
                "depth": depth,
                "cache_limit": cache_limit,
                "no_cache_median_ms": med_no_cache,
                "bounded_median_ms": med_bounded,
                "wall_saving_fraction": saving,
                "no_cache_peak_tracemalloc_bytes": peak_no_cache,
                "bounded_peak_tracemalloc_bytes": peak_bounded,
                "no_cache_operator_applications": baseline_result[3],
                "bounded_operator_applications": bounded_result[3],
                "exact_candidate_and_counter_equivalence": True,
                "execution_order_randomized": True,
            })

    per_seed = []
    for seed in seeds:
        rows = [r for r in raw if r["seed"] == seed]
        per_seed.append({
            "seed": seed,
            "equal_weight_depth_mix_wall_saving_fraction": float(
                np.mean([r["wall_saving_fraction"] for r in rows])
            ),
        })
    mix = [r["equal_weight_depth_mix_wall_saving_fraction"] for r in per_seed]
    depth_summaries = {}
    for depth in depths:
        rows = [r for r in raw if r["depth"] == depth]
        values = [r["wall_saving_fraction"] for r in rows]
        depth_summaries[str(depth)] = {
            "seed_count": len(values),
            "mean_wall_saving_fraction": float(np.mean(values)),
            "seed_bootstrap_95_ci": _bootstrap_mean_ci(values, 20261227 + depth, bootstrap_replicates),
            "mean_no_cache_peak_tracemalloc_bytes": float(np.mean([r["no_cache_peak_tracemalloc_bytes"] for r in rows])),
            "mean_bounded_peak_tracemalloc_bytes": float(np.mean([r["bounded_peak_tracemalloc_bytes"] for r in rows])),
            "mean_no_cache_operator_applications": float(np.mean([r["no_cache_operator_applications"] for r in rows])),
            "mean_bounded_operator_applications": float(np.mean([r["bounded_operator_applications"] for r in rows])),
        }
    mix_ci = _bootstrap_mean_ci(mix, 20261231, bootstrap_replicates)
    mean_saving = float(np.mean(mix))
    return {
        "protocol": {
            "seeds": list(seeds),
            "independent_seed_count": len(seeds),
            "depths": list(depths),
            "workload_mix": "equal weight per depth 2, 3, 4, 5; one generated task per seed and depth",
            "cache_limit_entries": cache_limit,
            "timing_repeats_per_policy_seed_depth": repeats,
            "timing": "warmup, alternating randomized policy order, median wall time; cache construction and version-space enumeration are inside timed call",
            "memory": "separate tracemalloc peak; Python allocations only, not process RSS",
            "correctness": "exact equality to reference full-program enumeration and equality of candidate/counter outputs between policies",
            "bootstrap_unit": "independent seed; depth conditions clustered within seed",
            "bootstrap_replicates": bootstrap_replicates,
            "acceptance": "equal-weight mix mean saving >=10% and seed-bootstrap lower 95% bound >5%; inspect depth-specific results and memory",
        },
        "summary": {
            "equal_weight_depth_mix_mean_wall_saving_fraction": mean_saving,
            "equal_weight_depth_mix_seed_bootstrap_95_ci": mix_ci,
            "gate5_bounded_workload_floor_met": bool(mean_saving >= 0.10 and mix_ci[0] > 0.05),
            "all_rows_exact_candidate_and_counter_equivalence": all(r["exact_candidate_and_counter_equivalence"] for r in raw),
        },
        "depth_summaries": depth_summaries,
        "per_seed": per_seed,
        "raw": raw,
        "limitations": [
            "Synthetic known nine-operator DSL only.",
            "This measures bounded prefix-state reuse during version-space enumeration, not the cost of discovering the cache policy or all upstream NRA learning lifecycle stages.",
            "tracemalloc is not process RSS; no energy measurement.",
            "A pass, if achieved, is limited to this synthesis subroutine and declared workload mix.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run()
    rendered = json.dumps(result, indent=2, allow_nan=False)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], indent=2))
