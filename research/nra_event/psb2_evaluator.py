"""Task-neutral PSB2 candidate evaluator.

Candidates execute in-process and must be trusted; this is not a sandbox.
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
PSB2_TASK_SCHEMAS: dict[str, dict[str, Any]] = {
    "basement": {"inputs": ("basement_vector",), "outputs": ("int",)},
    "bouncing-balls": {"inputs": ("float_1_100", "float_1_100", "int_1_20"), "outputs": ("float",)},
    "bowling": {"inputs": ("str",), "outputs": ("int",)},
    "camel-case": {"inputs": ("str_1_20",), "outputs": ("str",)},
    "coin-sums": {"inputs": ("int_1_10000",), "outputs": ("int", "int", "int", "int")},
    "cut-vector": {"inputs": ("positive_int_vector",), "outputs": ("int_vector", "int_vector")},
    "dice-game": {"inputs": ("int_1_1000", "int_1_1000"), "outputs": ("float",)},
    "find-pair": {"inputs": ("pair_vector", "target_int"), "outputs": ("int", "int")},
    "fizz-buzz": {"inputs": ("int_1_1m",), "outputs": ("str",)},
    "fuel-cost": {"inputs": ("fuel_vector",), "outputs": ("int",)},
    "gcd": {"inputs": ("int_1_1m", "int_1_1m"), "outputs": ("int",)},
    "indices-of-substring": {"inputs": ("str_1_20", "str_1_20"), "outputs": ("int_vector",)},
    "leaders": {"inputs": ("leaders_vector",), "outputs": ("int_vector",)},
    "luhn": {"inputs": ("luhn_vector",), "outputs": ("int",)},
    "mastermind": {"inputs": ("mastermind_code", "mastermind_code"), "outputs": ("int", "int")},
    "middle-character": {"inputs": ("str_1_100",), "outputs": ("str",)},
    "paired-digits": {"inputs": ("digits_str_2_20",), "outputs": ("int",)},
    "shopping-list": {"inputs": ("shopping_prices", "shopping_discounts"), "outputs": ("float",)},
    "snow-day": {"inputs": ("int_0_20", "float_0_20", "float_0_10", "float_0_1"), "outputs": ("float",)},
    "solve-boolean": {"inputs": ("boolean_expr",), "outputs": ("bool",)},
    "spin-words": {"inputs": ("str_0_20",), "outputs": ("str",)},
    "square-digits": {"inputs": ("int_0_1m",), "outputs": ("str",)},
    "substitution-cipher": {"inputs": ("str_0_26", "str_0_26", "str_0_26"), "outputs": ("str",)},
    "twitter": {"inputs": ("str_0_200",), "outputs": ("str",)},
    "vector-distance": {"inputs": ("float_vector_1_20", "float_vector_1_20"), "outputs": ("float",)},
}


@dataclass(frozen=True)
class PSB2Evaluation:
    problem: str
    total: int
    correct: int
    incorrect: int
    exceptions: int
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


def _valid(value: Any, kind: str) -> bool:
    if kind == "bool":
        return isinstance(value, bool)
    if kind == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "int_1_10000":
        return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 10000
    if kind == "int_0_1m":
        return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 1_000_000
    if kind == "int_0_20":
        return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 20
    if kind == "int_1_20":
        return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 20
    if kind == "float_1_100":
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value)) and 1.0 <= float(value) <= 100.0
    if kind == "float_0_20":
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value)) and 0.0 <= float(value) <= 20.0
    if kind == "float_0_10":
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value)) and 0.0 <= float(value) <= 10.0
    if kind == "float_0_1":
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value)) and 0.0 <= float(value) <= 1.0
    if kind == "int_1_1m":
        return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 1_000_000
    if kind == "int_1_1000":
        return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 1000
    if kind == "target_int":
        return isinstance(value, int) and not isinstance(value, bool) and -20_000 <= value <= 20_000
    if kind == "float":
        return isinstance(value, float) and math.isfinite(value)
    if kind == "str":
        return isinstance(value, str)
    if kind == "str_1_20":
        return isinstance(value, str) and 1 <= len(value) <= 20
    if kind == "basement_vector":
        return isinstance(value, list) and 1 <= len(value) <= 20 and all(
            isinstance(item, int) and not isinstance(item, bool) and -100 <= item <= 100
            for item in value
        )
    if kind == "positive_int_vector":
        return isinstance(value, list) and 1 <= len(value) <= 20 and all(
            isinstance(item, int) and not isinstance(item, bool) and 1 <= item <= 10000
            for item in value
        )
    if kind == "fuel_vector":
        return isinstance(value, list) and 1 <= len(value) <= 20 and all(
            isinstance(item, int) and not isinstance(item, bool) and 6 <= item <= 100000
            for item in value
        )
    if kind == "luhn_vector":
        return isinstance(value, list) and len(value) == 16 and all(
            isinstance(item, int) and not isinstance(item, bool) and 1 <= item <= 9
            for item in value
        )
    if kind == "shopping_prices":
        return isinstance(value, list) and 1 <= len(value) <= 20 and all(
            isinstance(item, (int, float)) and not isinstance(item, bool)
            and math.isfinite(float(item)) and 0.0 <= float(item) <= 50.0
            for item in value
        )
    if kind == "shopping_discounts":
        return isinstance(value, list) and 1 <= len(value) <= 20 and all(
            isinstance(item, (int, float)) and not isinstance(item, bool)
            and math.isfinite(float(item)) and 0.0 <= float(item) <= 100.0
            for item in value
        )
    if kind == "float_vector_1_20":
        return isinstance(value, list) and 1 <= len(value) <= 20 and all(
            isinstance(item, (int, float)) and not isinstance(item, bool)
            and math.isfinite(float(item)) and -100.0 <= float(item) <= 100.0
            for item in value
        )
    if kind == "digits_str_2_20":
        return isinstance(value, str) and 2 <= len(value) <= 20 and value.isdigit()
    if kind == "str_1_100":
        return isinstance(value, str) and 1 <= len(value) <= 100
    if kind == "str_0_20":
        return isinstance(value, str) and len(value) <= 20
    if kind == "str_0_26":
        return isinstance(value, str) and len(value) <= 26
    if kind == "str_0_200":
        return isinstance(value, str) and len(value) <= 200
    if kind == "boolean_expr":
        return isinstance(value, str) and 1 <= len(value) <= 20 and set(value) <= set("tf!&")
    if kind == "mastermind_code":
        return isinstance(value, str) and len(value) == 4 and set(value) <= set("BRWYOG")
    if kind == "int_vector":
        return isinstance(value, list) and all(
            isinstance(item, int) and not isinstance(item, bool) for item in value
        )
    if kind == "leaders_vector":
        return isinstance(value, list) and len(value) <= 20 and all(
            isinstance(item, int) and not isinstance(item, bool) and 0 <= item <= 1000
            for item in value
        )
    if kind == "pair_vector":
        return isinstance(value, list) and 2 <= len(value) <= 20 and all(
            isinstance(item, int) and not isinstance(item, bool) and -10_000 <= item <= 10_000
            for item in value
        )
    return False

def validate_psb2_example(problem: str, row: Mapping[str, Any]) -> None:
    if problem not in PSB2_TASK_SCHEMAS:
        raise ValueError(f"no evaluator schema for PSB2 problem {problem!r}")
    schema = PSB2_TASK_SCHEMAS[problem]
    input_fields = _indexed_fields(row, "input")
    output_fields = _indexed_fields(row, "output")
    if len(input_fields) != len(schema["inputs"]):
        raise ValueError(f"{problem}: expected {len(schema['inputs'])} inputs, got {len(input_fields)}")
    if len(output_fields) != len(schema["outputs"]):
        raise ValueError(f"{problem}: expected {len(schema['outputs'])} outputs, got {len(output_fields)}")
    for key, kind in zip(input_fields, schema["inputs"]):
        if not _valid(row[key], kind):
            raise ValueError(f"{problem}: {key} violates input type {kind}")
    for key, kind in zip(output_fields, schema["outputs"]):
        if not _valid(row[key], kind):
            raise ValueError(f"{problem}: {key} violates output type {kind}")
    if problem == "shopping-list" and len(row[input_fields[0]]) != len(row[input_fields[1]]):
        raise ValueError("shopping-list: both input vectors must have equal length")


def _equal(actual: Any, expected: Any) -> bool:
    if isinstance(expected, bool):
        return isinstance(actual, bool) and actual is expected
    if isinstance(expected, int):
        return isinstance(actual, int) and not isinstance(actual, bool) and actual == expected
    if isinstance(expected, float):
        return isinstance(actual, float) and math.isfinite(actual) and actual == expected
    if isinstance(expected, str):
        return isinstance(actual, str) and actual == expected
    if isinstance(expected, (list, tuple)):
        return isinstance(actual, (list, tuple)) and len(actual) == len(expected) and all(
            _equal(a, e) for a, e in zip(actual, expected)
        )
    if isinstance(expected, dict):
        return isinstance(actual, dict) and actual.keys() == expected.keys() and all(
            _equal(actual[key], expected[key]) for key in expected
        )
    return type(actual) is type(expected) and actual == expected


def evaluate_psb2_candidate(
    problem: str,
    solve: Callable[..., Any],
    examples: Sequence[Mapping[str, Any]],
) -> PSB2Evaluation:
    if problem not in PSB2_PROBLEMS:
        raise ValueError(f"unknown PSB2 problem: {problem!r}")
    if problem not in PSB2_TASK_SCHEMAS:
        raise ValueError(f"no evaluator schema for PSB2 problem: {problem!r}")
    if not callable(solve):
        raise TypeError("solve must be callable")
    if not examples:
        raise ValueError("examples must not be empty")

    latencies: list[float] = []
    correct = 0
    exceptions = 0
    started = time.perf_counter()

    for row in examples:
        validate_psb2_example(problem, row)
        input_fields = _indexed_fields(row, "input")
        output_fields = _indexed_fields(row, "output")
        args = [row[key] for key in input_fields]
        outputs = [row[key] for key in output_fields]
        expected: Any = outputs[0] if len(outputs) == 1 else tuple(outputs)
        case_started = time.perf_counter()
        try:
            actual = solve(*args)
            matches = _equal(actual, expected)
        except Exception:
            exceptions += 1
            matches = False
        latencies.append((time.perf_counter() - case_started) * 1000)
        if matches:
            correct += 1

    total = len(examples)
    ordered = sorted(latencies)
    p95_index = max(0, math.ceil(0.95 * total) - 1)
    return PSB2Evaluation(
        problem=problem,
        total=total,
        correct=correct,
        incorrect=total - correct,
        exceptions=exceptions,
        accuracy=correct / total,
        coverage=(total - exceptions) / total,
        mean_case_ms=mean(latencies),
        p95_case_ms=ordered[p95_index],
        total_wall_ms=(time.perf_counter() - started) * 1000,
    )
