"""Enumerative synthesis for a small, frozen single-loop integer grammar.

This is a deliberately narrow first vertical slice, not a general PSB2 solver.
It searches a shared typed DSL grammar; it does not contain a GCD implementation.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from time import perf_counter
from typing import Sequence

from research.nra_event.typed_program import (
    AssignMany,
    Expr,
    Return,
    Statement,
    StepLimitExceeded,
    While,
    binary,
    const,
    execute,
    var,
)


@dataclass(frozen=True)
class LoopSynthesisResult:
    program: tuple[Statement, ...] | None
    program_text: str | None
    programs_examined: int
    elapsed_ms: float
    training_examples: int

    def apply(self, first: int, second: int, *, max_steps: int = 10_000) -> int:
        if self.program is None:
            raise ValueError("no program was synthesized")
        return execute(self.program, {"a": first, "b": second}, max_steps=max_steps)


def _expressions() -> tuple[Expr, ...]:
    base = (var("a"), var("b"), const(0), const(1))
    generated = list(base)
    for op in ("add", "sub", "mod"):
        generated.extend(binary(op, left, right) for left, right in product(base, repeat=2))
    return tuple(generated)


def _condition_candidates() -> tuple[Expr, ...]:
    zero = const(0)
    candidates: list[Expr] = []
    for name in ("a", "b"):
        value = var(name)
        for op in ("ne", "gt", "lt"):
            candidates.append(binary(op, value, zero))
    return tuple(candidates)


def _render_expr(expr: Expr) -> str:
    if expr.op == "var":
        return str(expr.args[0])
    if expr.op == "abs":
        return f"abs({_render_expr(expr.args[0])})"
    if expr.op == "const":
        return repr(expr.args[0])
    if expr.op in {"add", "sub", "mod"}:
        symbols = {"add": "+", "sub": "-", "mod": "%"}
        return f"({_render_expr(expr.args[0])} {symbols[expr.op]} {_render_expr(expr.args[1])})"
    symbols = {"ne": "!=", "gt": ">", "lt": "<"}
    if expr.op in symbols:
        return f"({_render_expr(expr.args[0])} {symbols[expr.op]} {_render_expr(expr.args[1])})"
    return expr.op


def _format_program(condition: Expr, left: Expr, right: Expr, returned: Expr) -> str:
    return (
        f"while {_render_expr(condition)}:\n"
        f"    a, b = {_render_expr(left)}, {_render_expr(right)}  # simultaneous\n"
        f"return {_render_expr(returned)}"
    )


def synthesize_single_loop_integer(
    examples: Sequence[tuple[int, int, int]],
    *,
    max_steps: int = 1_000,
) -> LoopSynthesisResult:
    """Find a one-loop two-register program matching all (a,b)->g examples.

    Grammar: one while-loop; condition is a != 0, b != 0, a > 0, b > 0,
    a < 0, or b < 0; body simultaneously assigns a and b from depth-1
    expressions over a,b,0,1 using +,-,%; return is a,b,0,1,abs(a),or abs(b).
    """
    if not examples:
        raise ValueError("at least one training example is required")
    if type(max_steps) is not int:
        raise TypeError("max_steps must be an integer")
    if max_steps < 1:
        raise ValueError("max_steps must be positive")
    if any(
        isinstance(a, bool) or isinstance(b, bool) or isinstance(g, bool)
        or not isinstance(a, int) or not isinstance(b, int) or not isinstance(g, int)
        for a, b, g in examples
    ):
        raise TypeError("all training values must be integers")
    expressions = _expressions()
    conditions = _condition_candidates()
    returns = (var("a"), var("b"), const(0), const(1), Expr("abs", (var("a"),)), Expr("abs", (var("b"),)))
    examined = 0
    started = perf_counter()

    for condition in conditions:
        for left, right in product(expressions, repeat=2):
            assignments = AssignMany(("a", "b"), (left, right))
            loop = While(condition, (assignments,))
            for returned in returns:
                examined += 1
                program: tuple[Statement, ...] = (loop, Return(returned))
                valid = True
                for a, b, expected in examples:
                    try:
                        actual = execute(program, {"a": a, "b": b}, max_steps=max_steps)
                    except (ArithmeticError, KeyError, StepLimitExceeded, TypeError, ValueError):
                        valid = False
                        break
                    if actual != expected:
                        valid = False
                        break
                if valid:
                    return LoopSynthesisResult(
                        program=program,
                        program_text=_format_program(condition, left, right, returned),
                        programs_examined=examined,
                        elapsed_ms=(perf_counter() - started) * 1000,
                        training_examples=len(examples),
                    )
    return LoopSynthesisResult(
        program=None,
        program_text=None,
        programs_examined=examined,
        elapsed_ms=(perf_counter() - started) * 1000,
        training_examples=len(examples),
    )
