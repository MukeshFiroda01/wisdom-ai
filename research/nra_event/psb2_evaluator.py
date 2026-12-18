"""Task-neutral PSB2 candidate evaluator.

The evaluator does not implement task solutions. It checks a supplied callable
against PSB2 input/output rows, preserves multi-input/multi-output structure,
counts exceptions as failures, and reports per-case latency. Candidates execute
in-process and must therefore be trusted; this is not a sandbox or timeout
enforcer.
"""
from __future__ import annotations

import math
import re
import time
from dataclasses import asdict, dataclass
from statistics import mean
from typing import Any, Callable, Mapping, Sequence

from research.nra_event.psb2_adapter import PSB2_PROBLEMS

_FIELD = re.compile(r"^(input|output)(\d+)$")
_FLOAT_TASKS = frozenset({"bouncing-balls", "dice-game", "shopping-list", "snow-day", "vector-distance"})


@dataclass(frozen=True)
class PSB2Evaluation:
    problem: str
    total: int
    correct: int
    failed: int
    accuracy: float
    coverage: float
    mean_case_ms: float
    p95_case_ms: float
    total_wall_ms: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _indexed_fields(row: Mapping[str, Any], prefix: str) -> list[str]:
    indexed: list[tuple[int, str]] = []
    for key in row:
        match = _FIELD.match(str(key))
        if match and match.group(1) == prefix:
            indexed.append((int(match.group(2)), str(key)))
    indexed.sort()
    if not indexed or [i for i, _ in indexed] != list(range(1, len(indexed) + 1)):
        raise ValueError(f"expected contiguous {prefix}1..{prefix}N fields")
    return [key for _, key in indexed]


def _equal(actual: Any, expected: Any, *, float_tolerance: bool) -> bool:
    if isinstance(expected, bool):
        return isinstance(actual, bool) and actual is expected
    if isinstance(expected, int):
        return isinstance(actual, int) and not isinstance(actual, bool) and actual == expected
    if isinstance(expected, float):
        if not float_tolerance or isinstance(actual, bool) or not isinstance(actual, (int, float)):
            return type(actual) is float and actual == expected
        return math.isclose(float(actual), expected, rel_tol=1e-9, abs_tol=1e-9)
    if isinstance(expected, str):
        return isinstance(actual, str) and actual == expected
    if isinstance(expected, (list, tuple)):
        return (
            isinstance(actual, (list, tuple))
            and len(actual) == len(expected)
            and all(_equal(a, e, float_tolerance=float_tolerance) for a, e in zip(actual, expected))
        )
    if isinstance(expected, dict):
        return (
            isinstance(actual, dict)
            and actual.keys() == expected.keys()
            and all(_equal(actual[k], expected[k], float_tolerance=float_tolerance) for k in expected)
        )
    return type(actual) is type(expected) and actual == expected


def evaluate_psb2_candidate(
    problem: str,
    solve: Callable[..., Any],
    examples: Sequence[Mapping[str, Any]],
) -> PSB2Evaluation:
    """Evaluate solve(*inputs) against a frozen PSB2 example sequence.

    For one output field, the candidate returns that output directly. For
    multiple output fields, it returns a tuple/list in output-field order.
    Exceptions count as incorrect predictions and do not remove examples.
    """
    if problem not in PSB2_PROBLEMS:
        raise ValueError(f"unknown PSB2 problem: {problem!r}")
    if not callable(solve):
        raise TypeError("solve must be callable")
    if not examples:
        raise ValueError("examples must not be empty")

    latencies: list[float] = []
    correct = 0
    failed = 0
    started = time.perf_counter()
    float_tolerance = problem in _FLOAT_TASKS

    for row in examples:
        input_fields = _indexed_fields(row, "input")
        output_fields = _indexed_fields(row, "output")
        args = [row[key] for key in input_fields]
        expected_values = [row[key] for key in output_fields]
        expected: Any = expected_values[0] if len(expected_values) == 1 else tuple(expected_values)

        case_started = time.perf_counter()
        try:
            actual = solve(*args)
            matches = _equal(actual, expected, float_tolerance=float_tolerance)
        except Exception:
            failed += 1
            matches = False
        latencies.append((time.perf_counter() - case_started) * 1000)
        if matches:
            correct += 1

    total_wall_ms = (time.perf_counter() - started) * 1000
    ordered = sorted(latencies)
    p95_index = max(0, math.ceil(0.95 * len(ordered)) - 1)
    return PSB2Evaluation(
        problem=problem,
        total=len(examples),
        correct=correct,
        failed=failed,
        accuracy=correct / len(examples),
        coverage=(len(examples) - failed) / len(examples),
        mean_case_ms=mean(latencies),
        p95_case_ms=ordered[p95_index],
        total_wall_ms=total_wall_ms,
    )
