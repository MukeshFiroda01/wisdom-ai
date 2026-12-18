"""Isolated-process full-cost benchmark for predictive-state update strategies.

Each seed/method is measured in a fresh subprocess to make process peak RSS
meaningful. Training and inference are timed separately; all methods must
produce the same prefix-state sequence under the same fitted transition.
"""
from __future__ import annotations

import argparse
import json
import resource
import statistics
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path

import numpy as np

from research.nra_event.benchmark_predictive_state_updates import _make_process
from research.nra_event.predictive_state_updates import (
    fit_diagonal_transition,
    memoize_prefix_states,
    replay_every_prefix,
    update_incrementally,
)

METHODS = ("replay", "incremental", "memoized")


def _rss_bytes() -> int:
    # Linux GitHub runners report KiB; macOS reports bytes. This workflow runs Linux.
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(value * 1024)


def _worker(seed: int, method: str, dimensions: int, train_steps: int,
            test_steps: int, repeats: int) -> dict:
    train_events, train_states, test_events, truth, _, _ = _make_process(
        seed, dimensions, train_steps, test_steps, test_steps + 1, 0.0
    )
    fit_start = time.perf_counter()
    transition = fit_diagonal_transition(train_events, train_states)
    fit_wall_ms = (time.perf_counter() - fit_start) * 1000.0
    initial = train_states[-1]

    functions = {
        "replay": replay_every_prefix,
        "incremental": update_incrementally,
        "memoized": memoize_prefix_states,
    }
    fn = functions[method]
    # Warm-up is deliberately outside measured repetitions.
    warm = fn(test_events, initial, transition)
    if not np.allclose(warm.states, truth, rtol=1e-10, atol=1e-10):
        raise AssertionError(f"{method} does not match reference trajectory")

    samples = []
    cpu_samples = []
    for _ in range(repeats):
        cpu_start = time.process_time()
        wall_start = time.perf_counter()
        result = fn(test_events, initial, transition)
        samples.append((time.perf_counter() - wall_start) * 1000.0)
        cpu_samples.append((time.process_time() - cpu_start) * 1000.0)
        if not np.allclose(result.states, truth, rtol=1e-10, atol=1e-10):
            raise AssertionError(f"{method} changed trajectory during timing")

    tracemalloc.start()
    allocated = fn(test_events, initial, transition)
    _, peak_python_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {
        "seed": seed,
        "method": method,
        "fit_wall_ms": fit_wall_ms,
        "inference_wall_ms_median": statistics.median(samples),
        "inference_wall_ms_samples": samples,
        "inference_cpu_ms_median": statistics.median(cpu_samples),
        "peak_rss_bytes": _rss_bytes(),
        "peak_python_allocated_bytes": int(peak_python_bytes),
        "reported_state_count": int(allocated.retained_state_count),
        "output_state_bytes_float64": int(allocated.states.nbytes),
        "transition_evaluations": int(allocated.transition_evaluations),
        "rmse": float(np.sqrt(np.mean(np.square(allocated.states - truth)))),
    }


def _ci(values: list[float]) -> tuple[float, float, float]:
    mean = statistics.mean(values)
    if len(values) < 2:
        return mean, mean, mean
    # 95% Student-t critical values for n=10 (default) and conservative fallback.
    critical = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571,
                7: 2.447, 8: 2.365, 9: 2.306, 10: 2.262}.get(len(values), 1.96)
    half = critical * statistics.stdev(values) / np.sqrt(len(values))
    return mean, mean - half, mean + half


def run(seeds: int = 10, dimensions: int = 8, train_steps: int = 160,
        test_steps: int = 120, repeats: int = 5) -> dict:
    if seeds < 2 or dimensions < 1 or train_steps < 10 or test_steps < 1 or repeats < 3:
        raise ValueError("Use >=2 seeds, >=3 repeats, positive dimensions and sequence lengths")
    raw = []
    script = "research.nra_event.benchmark_predictive_state_costs"
    for seed_index in range(seeds):
        seed = 20261218 + seed_index
        # Rotate method order across seeds to reduce systematic order bias.
        order = list(METHODS)
        shift = seed_index % len(order)
        order = order[shift:] + order[:shift]
        for method in order:
            command = [
                sys.executable, "-m", script, "--worker", "--seed", str(seed),
                "--method", method, "--dimensions", str(dimensions),
                "--train-steps", str(train_steps), "--test-steps", str(test_steps),
                "--repeats", str(repeats),
            ]
            completed = subprocess.run(command, check=True, capture_output=True, text=True)
            raw.append(json.loads(completed.stdout))

    by_method = {}
    for method in METHODS:
        rows = [row for row in raw if row["method"] == method]
        by_method[method] = {
            "fit_wall_ms": _ci([row["fit_wall_ms"] for row in rows]),
            "inference_wall_ms": _ci([row["inference_wall_ms_median"] for row in rows]),
            "inference_cpu_ms": _ci([row["inference_cpu_ms_median"] for row in rows]),
            "peak_rss_bytes": _ci([float(row["peak_rss_bytes"]) for row in rows]),
            "peak_python_allocated_bytes": _ci([float(row["peak_python_allocated_bytes"]) for row in rows]),
            "output_state_bytes_float64": _ci([float(row["output_state_bytes_float64"]) for row in rows]),
            "transition_evaluations": _ci([float(row["transition_evaluations"]) for row in rows]),
            "rmse": _ci([row["rmse"] for row in rows]),
        }

    paired = {}
    for candidate in ("incremental", "memoized"):
        saving = []
        for seed in sorted({row["seed"] for row in raw}):
            lookup = {(row["seed"], row["method"]): row for row in raw}
            base = lookup[(seed, "replay")]["inference_wall_ms_median"]
            alt = lookup[(seed, candidate)]["inference_wall_ms_median"]
            saving.append(1.0 - alt / base)
        paired[candidate + "_vs_replay_relative_wall_saving"] = _ci(saving)

    # Reuse break-even is reported from measured fit + inference costs.
    # This arithmetic assumes the same fitted transition is reused; it is not
    # a second empirical run of 1,000 separate workloads.
    reuse = {}
    for count in (1, 10, 100, 1000):
        reuse[count] = {}
        for method in METHODS:
            row = by_method[method]
            reuse[count][method + "_amortized_ms"] = (
                row["fit_wall_ms"][0] / count + row["inference_wall_ms"][0]
            )

    return {
        "protocol": "fresh subprocess per seed/method; alternating method order; uninstrumented timing; separate tracemalloc pass",
        "seeds": seeds, "dimensions": dimensions, "train_steps": train_steps,
        "test_steps": test_steps, "timing_repeats": repeats,
        "methods": by_method, "paired": paired, "reuse_break_even_estimates": reuse,
        "raw": raw,
        "limitations": [
            "Synthetic diagonal affine process only; all methods use the same fitted transition.",
            "Peak RSS is process high-water mark and includes interpreter/import baseline; compare within this fixed runner.",
            "All methods return the full prefix trajectory; output_state_bytes_float64 is retained output size, not a method-specific cache. Memoization cache overhead is reflected only in peak RSS and peak Python allocation.",
            "Python allocation peak is measured in a separate pass and is not added to timing.",
            "Reuse estimates amortize measured fit time and assume the same model is reused; they are not separately timed 1/10/100/1000 workload batches.",
            "No physical energy meter or deployment/maintenance costs are included.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--seed", type=int, default=20261218)
    parser.add_argument("--method", choices=METHODS, default="incremental")
    parser.add_argument("--dimensions", type=int, default=8)
    parser.add_argument("--train-steps", type=int, default=160)
    parser.add_argument("--test-steps", type=int, default=120)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--seeds", type=int, default=10)
    args = parser.parse_args()
    if args.worker:
        result = _worker(args.seed, args.method, args.dimensions,
                         args.train_steps, args.test_steps, args.repeats)
    else:
        result = run(args.seeds, args.dimensions, args.train_steps,
                     args.test_steps, args.repeats)
    print(json.dumps(result, indent=2))
