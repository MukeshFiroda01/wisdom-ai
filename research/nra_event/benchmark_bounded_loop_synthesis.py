"""Multi-seed held-out audit for bounded single-loop integer synthesis.

The GCD function below is used only to create labels. The synthesizer receives
training I/O pairs and searches its frozen task-neutral DSL.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import time
import tracemalloc
from pathlib import Path

from research.nra_event.bounded_loop_synthesis import synthesize_single_loop_integer


def _pairs(seed: int, count: int, *, low: int, high: int) -> list[tuple[int, int]]:
    rng = random.Random(seed)
    pairs = [(rng.randint(low, high), rng.randint(low, high)) for _ in range(count)]
    return pairs


def _boundary_pairs(seed: int, count: int) -> list[tuple[int, int]]:
    """Signed and zero-containing inputs, deliberately outside training support."""
    rng = random.Random(seed)
    fixed = [
        (0, 0), (0, 1), (1, 0), (0, 1_000_000), (1_000_000, 0),
        (-1, 0), (0, -1), (-1, -1), (-48, 18), (48, -18),
        (-48, -18), (999_983, 999_979),
    ]
    random_cases = [
        (rng.randint(-1_000_000, 1_000_000), rng.randint(-1_000_000, 1_000_000))
        for _ in range(count)
    ]
    return fixed + random_cases


def _wilson(successes: int, total: int, z: float = 1.959963984540054) -> list[float]:
    rate = successes / total
    denominator = 1.0 + z * z / total
    center = (rate + z * z / (2.0 * total)) / denominator
    margin = z * math.sqrt(
        rate * (1.0 - rate) / total + z * z / (4.0 * total * total)
    ) / denominator
    return [max(0.0, center - margin), min(1.0, center + margin)]


def run(*, seeds: list[int], train_size: int, test_size: int, max_steps: int) -> dict:
    rows = []
    for seed in seeds:
        train_pairs = _pairs(seed * 2 + 1, train_size, low=1, high=1_000_000)
        test_pairs = _pairs(seed * 2 + 2, test_size, low=1, high=1_000_000)
        training = [(a, b, math.gcd(a, b)) for a, b in train_pairs]

        tracemalloc.start()
        wall_start = time.perf_counter()
        cpu_start = time.process_time()
        result = synthesize_single_loop_integer(training, max_steps=max_steps)
        cpu_ms = (time.process_time() - cpu_start) * 1000
        wall_ms = (time.perf_counter() - wall_start) * 1000
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        correct = 0
        errors = 0
        if result.program is not None:
            for a, b in test_pairs:
                try:
                    correct += result.apply(a, b, max_steps=max_steps) == math.gcd(a, b)
                except (ArithmeticError, RuntimeError, TypeError, ValueError):
                    errors += 1
        boundary_pairs = _boundary_pairs(seed * 2 + 3, 1_000)
        boundary_correct = 0
        boundary_errors = 0
        if result.program is not None:
            for a, b in boundary_pairs:
                try:
                    boundary_correct += result.apply(a, b, max_steps=max_steps) == math.gcd(a, b)
                except (ArithmeticError, RuntimeError, TypeError, ValueError):
                    boundary_errors += 1
        rows.append({
            "seed": seed,
            "boundary_examples": len(boundary_pairs),
            "boundary_correct": boundary_correct,
            "boundary_errors": boundary_errors,
            "boundary_accuracy": boundary_correct / len(boundary_pairs),
            "boundary_exact_success": boundary_correct == len(boundary_pairs) and boundary_errors == 0,
            "train_examples": train_size,
            "heldout_examples": test_size,
            "synthesized": result.program is not None,
            "program": result.program_text,
            "programs_examined": result.programs_examined,
            "synthesis_wall_ms": wall_ms,
            "synthesis_cpu_ms": cpu_ms,
            "synthesis_peak_python_bytes": peak_bytes,
            "heldout_correct": correct,
            "heldout_errors": errors,
            "heldout_accuracy": correct / test_size,
            "exact_heldout_success": correct == test_size and errors == 0,
        })
    successes = sum(row["exact_heldout_success"] for row in rows)
    return {
        "benchmark": "bounded_single_loop_integer_synthesis_gcd",
        "seeds": seeds,
        "train_examples_per_seed": train_size,
        "heldout_examples_per_seed": test_size,
        "input_range": [1, 1_000_000],
        "max_steps": max_steps,
        "seed_count": len(rows),
        "exact_seed_successes": successes,
        "aggregate_heldout_examples": len(rows) * test_size,
        "aggregate_heldout_correct": sum(row["heldout_correct"] for row in rows),
        "aggregate_heldout_accuracy": sum(row["heldout_correct"] for row in rows) / (len(rows) * test_size),
        "aggregate_heldout_accuracy_wilson_95": _wilson(
            sum(row["heldout_correct"] for row in rows), len(rows) * test_size
        ),
        "exact_seed_success_rate": successes / len(rows),
        "exact_seed_success_wilson_95": _wilson(successes, len(rows)),
        "aggregate_boundary_examples": sum(row["boundary_examples"] for row in rows),
        "aggregate_boundary_correct": sum(row["boundary_correct"] for row in rows),
        "aggregate_boundary_errors": sum(row["boundary_errors"] for row in rows),
        "aggregate_boundary_accuracy": sum(row["boundary_correct"] for row in rows) / sum(row["boundary_examples"] for row in rows),
        "boundary_exact_seed_successes": sum(row["boundary_exact_success"] for row in rows),
        "median_programs_examined": statistics.median(row["programs_examined"] for row in rows),
        "median_synthesis_wall_ms": statistics.median(row["synthesis_wall_ms"] for row in rows),
        "median_synthesis_cpu_ms": statistics.median(row["synthesis_cpu_ms"] for row in rows),
        "median_synthesis_peak_python_bytes": statistics.median(row["synthesis_peak_python_bytes"] for row in rows),
        "per_seed": rows,
        "scope_warning": (
            "One synthetic numeric task and a bounded one-loop grammar only. "
            "This is not a PSB2 run, cross-domain transfer, or evidence of general intelligence."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=[20261219, 20261220, 20261221, 20261222, 20261223])
    parser.add_argument("--train-size", type=int, default=200)
    parser.add_argument("--test-size", type=int, default=2000)
    parser.add_argument("--max-steps", type=int, default=1000)
    parser.add_argument("--output", type=Path, default=Path("/tmp/bounded-loop-gcd.json"))
    args = parser.parse_args()
    report = run(seeds=args.seeds, train_size=args.train_size, test_size=args.test_size, max_steps=args.max_steps)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "per_seed"}, indent=2))


if __name__ == "__main__":
    main()
