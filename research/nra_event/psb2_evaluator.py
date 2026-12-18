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



# Type/range contracts transcribed from Helmuth & Kelly (GECCO 2021), Table 1.
# Bounds are part of the benchmark contract, not learned from the examples.
PSB2_TASK_SCHEMAS: dict[str, dict[str, Any]] = {
    "gcd": {"inputs": ("int_pos", "int_pos"), "outputs": ("int",)},
    "dice-game": {"inputs": ("int_1_1000", "int_1_1000"), "outputs": ("float",)},
    "fizz-buzz": {"inputs": ("int_1_1m",), "outputs": ("str",)},
    "camel-case": {"inputs": ("str_1_20",), "outputs": ("str",)},
    "indices-of-substring": {"inputs": ("str_1_20", "str_1_20"), "outputs": ("int_vector",)},
    "leaders": {"inputs": ("int_vector_0_20",), "outputs": ("int_vector",)},
    "find-pair": {"inputs": ("int_vector_2_20", "int_-20k_20k"), "outputs": ("int", "int")},
    "mastermind": {"inputs": ("mastermind_code", "mastermind_code"), "outputs": ("int", "int")},
    "bowling": {"inputs": ("str",), "outputs": ("int",)},
}


def _matches_schema(value: Any, kind: str) -> bool:
    if kind == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "int_pos":
        return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 1_000_000
    if kind == "int_1_1000":
        return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 1000
    if kind == "int_1_1m":
        return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 1_000_000
    if kind == "int_-20k_20k":
        return isinstance(value, int) and not isinstance(value, bool) and -20_000 <= value <= 20_000
    if kind == "float":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == "str":
        return isinstance(value, str)
    if kind == "str_1_20":
        return isinstance(value, str) and 1 <= len(value) <= 20
    if kind == "mastermind_code":
        return isinstance(value, str) and len(value) == 4 and set(value) <= set("BRWYOG")
    if kind == "int_vector":
        return isinstance(value, list) and all(isinstance(x, int) and not isinstance(x, bool) for x in value)
    if kind == "int_vector_0_20":
        return isinstance(value, list) and len(value) <= 20 and all(
            isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 1000 for x in value
        )
    if kind == "int_vector_2_20":
        return isinstance(value, list) and 2 <= len(value) <= 20 and all(
            isinstance(x, int) and not isinstance(x, bool) and -10_000 <= x <= 10_000 for x in value
        )
    return False


def validate_psb2_example(problem: str, row: Mapping[str, Any]) -> None:
    """Raise ValueError when a row violates the selected task's public schema."""
    if problem not in PSB2_TASK_SCHEMAS:
        raise ValueError(f"no frozen task schema for PSB2 problem {problem!r}")
    schema = PSB2_TASK_SCHEMAS[problem]
    input_fields = _indexed_fields(row, "input")
    output_fields = _indexed_fields(row, "output")
    if len(input_fields) != len(schema["inputs"]):
        raise ValueError(f"{problem}: expected {len(schema['inputs'])} inputs, got {len(input_fields)}")
    if len(output_fields) != len(schema["outputs"]):
        raise ValueError(f"{problem}: expected {len(schema['outputs'])} outputs, got {len(output_fields)}")
    for key, kind in zip(input_fields, schema["inputs"]):
        if not _matches_schema(row[key], kind):
            raise ValueError(f"{problem}: {key} violates input type/range {kind}")
    for key, kind in zip(output_fields, schema["outputs"]):
        if not _matches_schema(row[key], kind):
            raise ValueError(f"{problem}: {key} violates output type {kind}")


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
        validate_psb2_example(problem, row)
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
