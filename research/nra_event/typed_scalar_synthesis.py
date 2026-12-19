"""Typed scalar-integer expression synthesis (no task-specific solver).

This first vertical slice deliberately handles expressions only. It provides
an explicit integer AST, a small typed grammar, bounded enumeration and an
exact-fit check over demonstrations. Control flow/loops are a later extension.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from time import perf_counter
from typing import Sequence


@dataclass(frozen=True)
class Expr:
    op: str
    args: tuple["Expr | int | str", ...]


def evaluate(expr: Expr, env: dict[str, int]) -> int:
    op = expr.op
    if op == "var":
        return env[str(expr.args[0])]
    if op == "const":
        return int(expr.args[0])
    values = [evaluate(arg, env) for arg in expr.args if isinstance(arg, Expr)]
    if op == "add":
        return values[0] + values[1]
    if op == "sub":
        return values[0] - values[1]
    if op == "mul":
        return values[0] * values[1]
    if op == "mod":
        if values[1] == 0:
            raise ZeroDivisionError
        return values[0] % values[1]
    if op == "neg":
        return -values[0]
    if op == "abs":
        return abs(values[0])
    raise ValueError(f"unknown expression operator: {op}")


def _by_cost(variable_names: Sequence[str], max_cost: int):
    buckets: dict[int, list[Expr]] = {1: [
        *(Expr("var", (name,)) for name in variable_names),
        *(Expr("const", (value,)) for value in (-1, 0, 1)),
    ]}
    for cost in range(2, max_cost + 1):
        found: list[Expr] = []
        for child_cost in range(1, cost):
            for child in buckets.get(child_cost, []):
                if child_cost + 1 == cost:
                    found.extend((Expr("neg", (child,)), Expr("abs", (child,))))
        for left_cost in range(1, cost - 1):
            right_cost = cost - 1 - left_cost
            for left, right in product(buckets.get(left_cost, []), buckets.get(right_cost, [])):
                found.extend(Expr(op, (left, right)) for op in ("add", "sub", "mul", "mod"))
        # Structural de-duplication preserves deterministic enumeration.
        buckets[cost] = list(dict.fromkeys(found))
    return buckets


@dataclass(frozen=True)
class ScalarSynthesisResult:
    expression: Expr | None
    candidates_examined: int
    elapsed_ms: float
    budget_exhausted: bool


def synthesize_scalar(
    examples: Sequence[tuple[dict[str, int], int]],
    *,
    max_cost: int = 5,
    candidate_budget: int = 100_000,
) -> ScalarSynthesisResult:
    """Find the first expression matching all examples within a hard budget."""
    if not examples:
        raise ValueError("at least one example is required")
    if max_cost < 1 or candidate_budget < 1:
        raise ValueError("max_cost and candidate_budget must be positive")
    names = tuple(sorted(examples[0][0]))
    if any(tuple(sorted(env)) != names for env, _ in examples):
        raise ValueError("all examples must provide the same variables")
    buckets = _by_cost(names, max_cost)
    started = perf_counter()
    examined = 0
    for cost in range(1, max_cost + 1):
        for expr in buckets.get(cost, []):
            if examined >= candidate_budget:
                return ScalarSynthesisResult(None, examined, (perf_counter() - started) * 1000, True)
            examined += 1
            try:
                if all(evaluate(expr, env) == target for env, target in examples):
                    return ScalarSynthesisResult(expr, examined, (perf_counter() - started) * 1000, False)
            except (KeyError, ZeroDivisionError):
                continue
    return ScalarSynthesisResult(None, examined, (perf_counter() - started) * 1000, False)
