"""Leakage-audited PSB2 GCD pilot for external G2 benchmark intake.

This is a one-problem-family external diagnostic, not the 200-unseen-task G2
acceptance experiment. It exercises the published PSB2 examples and the
existing bounded-loop integer synthesizer; it does not claim the nine-operator
library selector has been evaluated on PSB2.
"""
from __future__ import annotations

import argparse
import json
import math
import time
import tracemalloc
from pathlib import Path
from typing import Any

from research.nra_event.bounded_loop_synthesis import synthesize_single_loop_integer
from research.nra_event.psb2_adapter import load_psb2_split, psb2_source_url


def _gcd_example(row: dict[str, Any]) -> tuple[int, int, int]:
    required = ("input1", "input2", "output1")
    missing = [key for key in required if key not in row]
    if missing:
        raise ValueError(f"PSB2 gcd row missing required fields: {missing}")
    values = tuple(row[key] for key in required)
    if any(type(value) is not int for value in values):
        raise TypeError("PSB2 gcd input1, input2 and output1 must be integers")
    a, b, expected = values
    if expected != math.gcd(a, b):
        raise ValueError(f"PSB2 gcd label disagrees with math.gcd for ({a}, {b})")
    return a, b, expected


def _input_key(row: dict[str, Any]) -> tuple[int, int]:
    a, b, _ = _gcd_example(row)
    return a, b


def run(*, cache_dir: str | Path, seed: int = 20270101,
        n_train: int = 200, n_test: int = 2000,
        max_steps: int = 1000) -> dict:
    split = load_psb2_split(
        "gcd", cache_dir, n_train=n_train, n_test=n_test, seed=seed
    )
    train = [_gcd_example(row) for row in split.train]
    test = [_gcd_example(row) for row in split.test]
    train_inputs = {_input_key(row) for row in split.train}
    test_inputs = {_input_key(row) for row in split.test}
    if train_inputs & test_inputs:
        raise AssertionError("PSB2 train/test input overlap detected")
    if len(test_inputs) != len(test):
        raise AssertionError("PSB2 test inputs are not unique")

    tracemalloc.start()
    wall_start = time.perf_counter()
    cpu_start = time.process_time()
    result = synthesize_single_loop_integer(train, max_steps=max_steps)
    synthesis_cpu_ms = (time.process_time() - cpu_start) * 1000.0
    synthesis_wall_ms = (time.perf_counter() - wall_start) * 1000.0
    _, peak_python_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # Time the conventional exact reference and synthesized-program
    # evaluation separately from discovery. This is a specialized lower-bound
    # baseline, not a like-for-like general synthesis competitor.
    tracemalloc.start()
    baseline_wall_start = time.perf_counter()
    baseline_cpu_start = time.process_time()
    baseline_correct = sum(
        math.gcd(a, b) == expected for a, b, expected in test
    )
    baseline_cpu_ms = (time.process_time() - baseline_cpu_start) * 1000.0
    baseline_wall_ms = (time.perf_counter() - baseline_wall_start) * 1000.0
    _, baseline_peak_python_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    correct = wrong = exceptions = 0
    tracemalloc.start()
    evaluation_wall_start = time.perf_counter()
    evaluation_cpu_start = time.process_time()
    if result.program is None:
        exceptions = len(test)
    else:
        for a, b, expected in test:
            try:
                actual = result.apply(a, b, max_steps=max_steps)
            except (ArithmeticError, RuntimeError, TypeError, ValueError):
                exceptions += 1
                continue
            if actual == expected:
                correct += 1
            else:
                wrong += 1
    evaluation_cpu_ms = (time.process_time() - evaluation_cpu_start) * 1000.0
    evaluation_wall_ms = (time.perf_counter() - evaluation_wall_start) * 1000.0
    _, evaluation_peak_python_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    def stats(rows):
        pairs = [(a, b) for a, b, _ in rows]
        return {
            "examples": len(rows),
            "negative_input_examples": sum(a < 0 or b < 0 for a, b in pairs),
            "zero_input_examples": sum(a == 0 or b == 0 for a, b in pairs),
            "positive_only_examples": sum(a > 0 and b > 0 for a, b in pairs),
            "max_abs_input": max((max(abs(a), abs(b)) for a, b in pairs), default=0),
        }

    return {
        "benchmark": "PSB2_GCD_external_single_family_pilot",
        "protocol": {
            "dataset": "PSB2",
            "dataset_version": split.dataset_version,
            "dataset_license": split.dataset_license,
            "dataset_doi": split.dataset_doi,
            "problem_family": "gcd",
            "seed": seed,
            "requested_train": n_train,
            "requested_test": n_test,
            "edge_cases_in_training": True,
            "random_train_test_disjoint": True,
            "duplicate_random_rows_removed": split.random_duplicate_rows_excluded_count,
            "edge_random_overlap_excluded": split.edge_random_overlap_excluded_count,
            "train_test_input_overlap": 0,
            "synthesis_max_steps": max_steps,
            "synthesizer": "existing bounded-loop integer synthesizer",
            "not_evaluated": "nine-operator NRA shared-library selector",
        },
        "source_files": {
            "edge_jsonl_url": psb2_source_url("gcd", "edge"),
            "edge_jsonl_sha256": split.edge_sha256,
            "random_jsonl_url": psb2_source_url("gcd", "random"),
            "random_jsonl_sha256": split.random_sha256,
        },
        "train_schema": stats(train),
        "test_schema": stats(test),
        "conventional_reference": {
            "name": "math.gcd",
            "role": "specialized exact lower-bound baseline, not a general synthesis competitor",
            "test_examples": len(test),
            "exact_matches_to_PSB2_labels": baseline_correct,
            "wall_ms": baseline_wall_ms,
            "cpu_ms": baseline_cpu_ms,
            "peak_python_bytes": baseline_peak_python_bytes,
        },
        "synthesis": {
            "synthesized": result.program is not None,
            "program": result.program_text,
            "programs_examined": result.programs_examined,
            "wall_ms": synthesis_wall_ms,
            "cpu_ms": synthesis_cpu_ms,
            "peak_python_bytes": peak_python_bytes,
            "evaluation_wall_ms": evaluation_wall_ms,
            "evaluation_cpu_ms": evaluation_cpu_ms,
            "evaluation_peak_python_bytes": evaluation_peak_python_bytes,
            "test_examples": len(test),
            "correct": correct,
            "wrong_answers": wrong,
            "exceptions_or_no_program": exceptions,
            "exact_accuracy": correct / len(test) if test else None,
            "exact_success": correct == len(test) and wrong == 0 and exceptions == 0,
        },
        "scope_warning": (
            "One PSB2 problem family and one bounded-loop synthesizer only. "
            "This is not 200 unseen task families, not a nine-operator NRA "
            "library evaluation, and not a G2 pass."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache-dir", type=Path, default=Path(".cache/psb2"))
    parser.add_argument("--seed", type=int, default=20270101)
    parser.add_argument("--train", type=int, default=200)
    parser.add_argument("--test", type=int, default=2000)
    parser.add_argument("--max-steps", type=int, default=1000)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(
        cache_dir=args.cache_dir, seed=args.seed, n_train=args.train,
        n_test=args.test, max_steps=args.max_steps,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "protocol": report["protocol"],
        "synthesis": report["synthesis"],
        "source_files": report["source_files"],
    }, indent=2))


if __name__ == "__main__":
    main()
