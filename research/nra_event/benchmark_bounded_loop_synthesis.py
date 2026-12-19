"""Paired positive-only vs signed/zero GCD synthesis audit.

The GCD function is used only to generate I/O labels. Both cohorts search
the same frozen, task-neutral bounded-loop grammar.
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
    return [(rng.randint(low, high), rng.randint(low, high)) for _ in range(count)]


def _boundary_pairs(seed: int, count: int) -> list[tuple[int, int]]:
    """Shared evaluation set containing signed, zero, and positive inputs."""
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


def _signed_training_pairs(seed: int, count: int) -> list[tuple[int, int]]:
    """Ensure sign and zero coverage, then fill with seeded random signed pairs."""
    fixed = [
        (0, 0), (0, 17), (17, 0), (0, -17), (-19, 0),
        (48, 18), (-48, 18), (48, -18), (-48, -18),
        (391, -299), (-391, 299), (-123_456, -7_890),
        (1_000_000, -1), (-1_000_000, 1), (999_983, 999_979),
        (-999_983, -999_979),
    ]
    if count < len(fixed):
        raise ValueError(f"signed training requires at least {len(fixed)} examples")
    return fixed + _pairs(seed, count - len(fixed), low=-1_000_000, high=1_000_000)


def _wilson(successes: int, total: int, z: float = 1.959963984540054) -> list[float]:
    rate = successes / total
    denominator = 1.0 + z * z / total
    center = (rate + z * z / (2.0 * total)) / denominator
    margin = z * math.sqrt(
        rate * (1.0 - rate) / total + z * z / (4.0 * total * total)
    ) / denominator
    return [max(0.0, center - margin), min(1.0, center + margin)]


def _evaluate(result, pairs: list[tuple[int, int]], max_steps: int) -> dict:
    correct = 0
    wrong = 0
    exceptions = 0
    if result.program is not None:
        for a, b in pairs:
            try:
                actual = result.apply(a, b, max_steps=max_steps)
                if actual == math.gcd(a, b):
                    correct += 1
                else:
                    wrong += 1
            except (ArithmeticError, RuntimeError, TypeError, ValueError):
                exceptions += 1
    else:
        exceptions = len(pairs)
    return {
        "examples": len(pairs),
        "correct": correct,
        "wrong_answers": wrong,
        "exceptions_or_no_program": exceptions,
        "accuracy": correct / len(pairs),
        "exact_success": correct == len(pairs) and wrong == 0 and exceptions == 0,
    }


def _synthesize(training: list[tuple[int, int, int]], max_steps: int) -> tuple[object, dict]:
    tracemalloc.start()
    wall_start = time.perf_counter()
    cpu_start = time.process_time()
    result = synthesize_single_loop_integer(training, max_steps=max_steps)
    cpu_ms = (time.process_time() - cpu_start) * 1000
    wall_ms = (time.perf_counter() - wall_start) * 1000
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return result, {
        "synthesized": result.program is not None,
        "program": result.program_text,
        "programs_examined": result.programs_examined,
        "synthesis_wall_ms": wall_ms,
        "synthesis_cpu_ms": cpu_ms,
        "synthesis_peak_python_bytes": peak_bytes,
    }


def run(*, seeds: list[int], train_size: int, test_size: int, max_steps: int) -> dict:
    rows = []
    for seed in seeds:
        positive_train = _pairs(seed * 2 + 1, train_size, low=1, high=1_000_000)
        positive_test = _pairs(seed * 2 + 2, test_size, low=1, high=1_000_000)
        boundary_test = _boundary_pairs(seed * 2 + 3, 1_000)
        signed_train = _signed_training_pairs(seed * 2 + 4, train_size)

        cohorts = {}
        for name, pairs in (
            ("positive_only", positive_train),
            ("signed_zero", signed_train),
        ):
            training = [(a, b, math.gcd(a, b)) for a, b in pairs]
            result, cost = _synthesize(training, max_steps)
            cohorts[name] = {
                **cost,
                "train_examples": len(training),
                "positive_heldout": _evaluate(result, positive_test, max_steps),
                "signed_zero_boundary": _evaluate(result, boundary_test, max_steps),
            }
        rows.append({"seed": seed, "cohorts": cohorts})

    summaries = {}
    for name in ("positive_only", "signed_zero"):
        entries = [row["cohorts"][name] for row in rows]
        positive = [entry["positive_heldout"] for entry in entries]
        boundary = [entry["signed_zero_boundary"] for entry in entries]
        total_positive = sum(item["examples"] for item in positive)
        total_boundary = sum(item["examples"] for item in boundary)
        correct_positive = sum(item["correct"] for item in positive)
        correct_boundary = sum(item["correct"] for item in boundary)
        summaries[name] = {
            "seed_successes": sum(entry["synthesized"] for entry in entries),
            "positive_heldout_examples": total_positive,
            "positive_heldout_correct": correct_positive,
            "positive_heldout_accuracy": correct_positive / total_positive,
            "positive_heldout_wilson_95": _wilson(correct_positive, total_positive),
            "signed_zero_boundary_examples": total_boundary,
            "signed_zero_boundary_correct": correct_boundary,
            "signed_zero_boundary_wrong_answers": sum(item["wrong_answers"] for item in boundary),
            "signed_zero_boundary_exceptions_or_no_program": sum(
                item["exceptions_or_no_program"] for item in boundary
            ),
            "signed_zero_boundary_accuracy": correct_boundary / total_boundary,
            "signed_zero_boundary_wilson_95": _wilson(correct_boundary, total_boundary),
            "exact_boundary_seed_successes": sum(item["exact_success"] for item in boundary),
            "median_programs_examined": statistics.median(entry["programs_examined"] for entry in entries),
            "median_synthesis_wall_ms": statistics.median(entry["synthesis_wall_ms"] for entry in entries),
            "median_synthesis_cpu_ms": statistics.median(entry["synthesis_cpu_ms"] for entry in entries),
            "median_synthesis_peak_python_bytes": statistics.median(
                entry["synthesis_peak_python_bytes"] for entry in entries
            ),
        }
    return {
        "benchmark": "paired_positive_vs_signed_zero_bounded_loop_gcd_synthesis",
        "seeds": seeds,
        "train_examples_per_cohort_per_seed": train_size,
        "positive_heldout_examples_per_seed": test_size,
        "signed_zero_boundary_examples_per_seed": 1_012,
        "max_steps": max_steps,
        "same_frozen_task_neutral_grammar": True,
        "cohort_summaries": summaries,
        "per_seed": rows,
        "scope_warning": (
            "One synthetic numeric task and a bounded one-loop grammar only. "
            "This is not a PSB2 run, cross-domain transfer, or evidence of general intelligence."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=[
        20261219, 20261220, 20261221, 20261222, 20261223
    ])
    parser.add_argument("--train-size", type=int, default=200)
    parser.add_argument("--test-size", type=int, default=2000)
    parser.add_argument("--max-steps", type=int, default=1000)
    parser.add_argument("--output", type=Path, default=Path("/tmp/bounded-loop-gcd.json"))
    args = parser.parse_args()
    report = run(
        seeds=args.seeds,
        train_size=args.train_size,
        test_size=args.test_size,
        max_steps=args.max_steps,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "per_seed"}, indent=2))


if __name__ == "__main__":
    main()
